"""Process Mining & BPMN Conformance Engine for Passau ILS/SÄE Flood Response."""

from collections import Counter, defaultdict
from pathlib import Path
import statistics
from typing import Any, Dict, List, Optional, Tuple

from .config import load_event_log_data
from .db import get_connection


def _percentile(values: List[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = (len(ordered) - 1) * pct
    lo = int(idx)
    hi = min(lo + 1, len(ordered) - 1)
    frac = idx - lo
    return round(ordered[lo] * (1 - frac) + ordered[hi] * frac, 1)


def run_process_mining(
    min_meldestufe: Optional[int] = None,
    db_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Discover Directly-Follows Graph (DFG), variants, SLA bottlenecks, and BPMN conformance
    across flood response cases stored in SQLite.
    """
    ref_log = load_event_log_data()
    model = ref_log["reference_bpmn_model"]
    activity_meta = {a["id"]: a for a in model["activities"]}
    precedence_rules: List[Tuple[str, str]] = [
        (pair[0], pair[1]) for pair in model["precedence_rules"]
    ]

    conn = get_connection(db_path)
    try:
        if min_meldestufe is not None:
            case_rows = conn.execute(
                "SELECT * FROM crisis_cases WHERE meldestufe >= ? ORDER BY case_id",
                (min_meldestufe,),
            ).fetchall()
        else:
            case_rows = conn.execute("SELECT * FROM crisis_cases ORDER BY case_id").fetchall()

        cases = [dict(r) for r in case_rows]
        case_ids = [c["case_id"] for c in cases]
        events_by_case: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        if case_ids:
            placeholders = ",".join("?" for _ in case_ids)
            ev_rows = conn.execute(
                f"""
                SELECT case_id, seq_no, activity, offset_min, resource, sector
                FROM event_log
                WHERE case_id IN ({placeholders})
                ORDER BY case_id, seq_no ASC
                """,
                case_ids,
            ).fetchall()
            for r in ev_rows:
                events_by_case[r["case_id"]].append(dict(r))
    finally:
        conn.close()

    edge_durations: Dict[Tuple[str, str], List[int]] = defaultdict(list)
    edge_sla_breaches: Dict[Tuple[str, str], int] = defaultdict(int)
    node_counts: Counter = Counter()
    node_incoming_deltas: Dict[str, List[int]] = defaultdict(list)
    node_sla_breaches: Counter = Counter()

    variant_map: Dict[Tuple[str, ...], List[Dict[str, Any]]] = defaultdict(list)
    case_reports: List[Dict[str, Any]] = []

    for c in cases:
        cid = c["case_id"]
        ms = int(c["meldestufe"])
        evs = events_by_case[cid]
        trace = [e["activity"] for e in evs]
        first_pos: Dict[str, int] = {}

        for idx, ev in enumerate(evs):
            act = ev["activity"]
            node_counts[act] += 1
            if act not in first_pos:
                first_pos[act] = idx
            if idx > 0:
                prev = evs[idx - 1]
                delta = max(0, int(ev["offset_min"]) - int(prev["offset_min"]))
                pair = (prev["activity"], act)
                edge_durations[pair].append(delta)
                node_incoming_deltas[act].append(delta)
                sla = activity_meta.get(act, {}).get("sla_minutes", 120)
                if delta > sla:
                    edge_sla_breaches[pair] += 1
                    node_sla_breaches[act] += 1

        # Conformance checks
        mandatory = [
            a["id"] for a in model["activities"] if int(a["mandatory_from_ms"]) <= ms
        ]
        missing_mandatory = [m for m in mandatory if m not in first_pos]

        precedence_violations: List[str] = []
        for before_act, after_act in precedence_rules:
            if before_act in first_pos and after_act in first_pos:
                if first_pos[before_act] > first_pos[after_act]:
                    precedence_violations.append(f"{after_act} executed before {before_act}")

        counts_in_case = Counter(trace)
        rework_acts = [act for act, cnt in counts_in_case.items() if cnt > 1]

        sla_breaches_in_case: List[str] = []
        for idx in range(1, len(evs)):
            delta = int(evs[idx]["offset_min"]) - int(evs[idx - 1]["offset_min"])
            act = evs[idx]["activity"]
            sla = activity_meta.get(act, {}).get("sla_minutes", 120)
            if delta > sla:
                sla_breaches_in_case.append(f"{act} (+{delta - sla}m over {sla}m SLA)")

        total_lead_min = int(evs[-1]["offset_min"]) - int(evs[0]["offset_min"]) if evs else 0

        # Fitness penalty model (structural + SLA conformance)
        penalty = (
            18.0 * len(missing_mandatory)
            + 14.0 * len(precedence_violations)
            + 8.0 * len(rework_acts)
            + 5.0 * len(sla_breaches_in_case)
        )
        fitness_pct = round(max(0.0, 100.0 - penalty), 1)
        is_structurally_conformant = (
            len(missing_mandatory) == 0
            and len(precedence_violations) == 0
            and len(rework_acts) == 0
        )

        case_report = {
            "case_id": cid,
            "campaign": c["campaign"],
            "meldestufe": ms,
            "peak_donau_cm": c["peak_donau_cm"],
            "event_count": len(evs),
            "total_lead_min": total_lead_min,
            "fitness_pct": fitness_pct,
            "structurally_conformant": is_structurally_conformant,
            "missing_mandatory": missing_mandatory,
            "precedence_violations": precedence_violations,
            "rework_activities": rework_acts,
            "sla_breaches": sla_breaches_in_case,
        }
        case_reports.append(case_report)
        variant_map[tuple(trace)].append(case_report)

    # Build DFG nodes
    dfg_nodes: List[Dict[str, Any]] = []
    for act_meta in model["activities"]:
        aid = act_meta["id"]
        deltas = node_incoming_deltas.get(aid, [])
        freq = node_counts.get(aid, 0)
        breaches = node_sla_breaches.get(aid, 0)
        dfg_nodes.append(
            {
                "id": aid,
                "label": act_meta["label"],
                "sla_minutes": act_meta["sla_minutes"],
                "mandatory_from_ms": act_meta["mandatory_from_ms"],
                "frequency": freq,
                "median_wait_min": round(statistics.median(deltas), 1) if deltas else 0.0,
                "p90_wait_min": _percentile(deltas, 0.90),
                "sla_breaches": breaches,
                "sla_breach_rate_pct": round(100.0 * breaches / max(1, len(deltas)), 1),
            }
        )

    # Build DFG edges
    dfg_edges: List[Dict[str, Any]] = []
    for (src, tgt), durs in edge_durations.items():
        med = round(statistics.median(durs), 1)
        mean_val = round(statistics.mean(durs), 1)
        p90 = _percentile(durs, 0.90)
        breaches = edge_sla_breaches[(src, tgt)]
        target_sla = activity_meta.get(tgt, {}).get("sla_minutes", 120)
        bottleneck_index = round((med / max(1, target_sla)) * (len(durs) / max(1, len(cases))), 3)
        dfg_edges.append(
            {
                "source": src,
                "target": tgt,
                "count": len(durs),
                "median_min": med,
                "mean_min": mean_val,
                "p90_min": p90,
                "sla_breaches": breaches,
                "target_sla_min": target_sla,
                "bottleneck_index": bottleneck_index,
            }
        )
    dfg_edges.sort(key=lambda e: (e["bottleneck_index"], e["count"]), reverse=True)

    # Build variants list
    variants: List[Dict[str, Any]] = []
    for idx, (trace_tuple, v_cases) in enumerate(
        sorted(variant_map.items(), key=lambda kv: len(kv[1]), reverse=True), start=1
    ):
        avg_lead = round(statistics.mean(c["total_lead_min"] for c in v_cases), 1)
        avg_fit = round(statistics.mean(c["fitness_pct"] for c in v_cases), 1)
        variants.append(
            {
                "variant_id": f"V{idx}",
                "case_count": len(v_cases),
                "share_pct": round(100.0 * len(v_cases) / max(1, len(cases)), 1),
                "avg_lead_min": avg_lead,
                "avg_fitness_pct": avg_fit,
                "structurally_conformant": all(c["structurally_conformant"] for c in v_cases),
                "sequence": list(trace_tuple),
                "case_ids": [c["case_id"] for c in v_cases],
            }
        )

    total_cases = len(case_reports)
    conformant_cases = sum(1 for c in case_reports if c["structurally_conformant"])
    avg_fitness = round(statistics.mean(c["fitness_pct"] for c in case_reports), 1) if case_reports else 0.0
    avg_lead_time = round(statistics.mean(c["total_lead_min"] for c in case_reports), 1) if case_reports else 0.0

    top_bottlenecks = [
        e for e in dfg_edges if e["sla_breaches"] > 0 or e["median_min"] > e["target_sla_min"]
    ][:4]

    recommendations = _generate_is_recommendations(dfg_nodes, top_bottlenecks, case_reports)

    return {
        "metadata": ref_log["metadata"],
        "model_id": model["model_id"],
        "kpis": {
            "total_cases": total_cases,
            "variant_count": len(variants),
            "structural_conformance_pct": round(100.0 * conformant_cases / max(1, total_cases), 1),
            "mean_fitness_pct": avg_fitness,
            "mean_end_to_end_min": avg_lead_time,
            "total_sla_breaches": sum(len(c["sla_breaches"]) for c in case_reports),
        },
        "dfg": {
            "nodes": dfg_nodes,
            "edges": dfg_edges,
        },
        "variants": variants,
        "cases": case_reports,
        "top_bottlenecks": top_bottlenecks,
        "recommendations": recommendations,
    }


def _generate_is_recommendations(
    dfg_nodes: List[Dict[str, Any]],
    top_bottlenecks: List[Dict[str, Any]],
    case_reports: List[Dict[str, Any]],
) -> List[Dict[str, str]]:
    """Synthesize concrete Information Systems process-redesign recommendations from log evidence."""
    recs: List[Dict[str, str]] = []

    sandbag_node = next((n for n in dfg_nodes if n["id"] == "Sandbag_Logistics_Trigger"), None)
    if sandbag_node and sandbag_node["sla_breaches"] > 0:
        recs.append(
            {
                "title": "Pre-Stage Sandbag Logistics via Predictive HND Trigger (MS2 -> Bauhof API)",
                "evidence": (
                    f"Sandbag_Logistics_Trigger breached its {sandbag_node['sla_minutes']}m SLA in "
                    f"{sandbag_node['sla_breaches']} transitions (median wait {sandbag_node['median_wait_min']}m, "
                    f"p90 {sandbag_node['p90_wait_min']}m) plus rework in multi-wave surges."
                ),
                "expected_impact": "Cuts mobilization delay by ~40-55 min before MS3/MS4 crest arrival.",
            }
        )

    prec_count = sum(len(c["precedence_violations"]) for c in case_reports)
    if prec_count > 0:
        recs.append(
            {
                "title": "Enforce Digital BPMN Gateways in ILS Passau Dispatch UI",
                "evidence": (
                    f"{prec_count} precedence violation(s) detected where road closures or field actions "
                    f"occurred out of sequence relative to SÄE_Crisis_Staff_Convene."
                ),
                "expected_impact": "Eliminates uncoordinated sector closures and improves inter-agency auditability.",
            }
        )

    if top_bottlenecks:
        b = top_bottlenecks[0]
        recs.append(
            {
                "title": f"Automate Handoff: {b['source']} -> {b['target']}",
                "evidence": (
                    f"Highest bottleneck index ({b['bottleneck_index']}) with median {b['median_min']}m "
                    f"against {b['target_sla_min']}m SLA ({b['sla_breaches']} breaches)."
                ),
                "expected_impact": "Automated dispatch pre-alerts reduce transition tail latency (p90).",
            }
        )

    return recs
