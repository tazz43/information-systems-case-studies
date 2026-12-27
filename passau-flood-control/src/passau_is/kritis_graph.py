"""KRITIS spatial asset evaluation and directed cascading dependency propagation."""

from pathlib import Path
from typing import Any, Dict, List, Optional

from .db import get_connection
from .hydrology import compute_confluence_backwater


def _piecewise_direct_exposure(level_cm: float, warn_cm: int, critical_cm: int, fail_cm: int) -> float:
    """
    Compute normalized direct flood exposure in [0.0, 1.0].

    - Below warn_cm: ramps gently from 0.0 to 0.15 as level approaches warn_cm within 60 cm.
    - warn_cm -> critical_cm: 0.20 -> 0.55
    - critical_cm -> fail_cm: 0.55 -> 0.95
    - Above fail_cm: approaches 1.0
    """
    if level_cm <= warn_cm - 60:
        return 0.0
    if level_cm < warn_cm:
        return round(0.18 * ((level_cm - (warn_cm - 60)) / 60.0), 4)
    if level_cm < critical_cm:
        span = max(1, critical_cm - warn_cm)
        return round(0.20 + 0.35 * ((level_cm - warn_cm) / span), 4)
    if level_cm < fail_cm:
        span = max(1, fail_cm - critical_cm)
        return round(0.55 + 0.40 * ((level_cm - critical_cm) / span), 4)
    overshoot = min(1.0, (level_cm - fail_cm) / 150.0)
    return round(min(1.0, 0.95 + 0.05 * overshoot), 4)


def _risk_band(score: float) -> str:
    if score >= 0.75:
        return "CRITICAL"
    if score >= 0.50:
        return "HIGH"
    if score >= 0.22:
        return "ELEVATED"
    return "NOMINAL"


def mitigated_exposure(raw_direct: float, reduction: float, level_cm: float, fail_cm: int) -> float:
    """Direct exposure left after protection; protection weakens once water is far above fail_cm."""
    reduction = min(0.70, max(0.0, float(reduction)))
    if level_cm > fail_cm + 80:
        reduction *= 0.45
    return round(raw_direct * (1.0 - reduction), 4)


def propagate_cascade(mitigated_direct: Dict[str, float], deps: List[Dict[str, Any]]) -> Dict[str, float]:
    """Propagate stress along dependencies (3 passes cover Passau's 3-tier network)."""
    total_scores = dict(mitigated_direct)
    for _ in range(3):
        updated = dict(mitigated_direct)
        for dep in deps:
            src, tgt = dep["source_id"], dep["target_id"]
            src_stress = max(0.0, total_scores[src] - 0.15) / 0.85
            incoming_cascade = round(0.45 * float(dep["weight"]) * src_stress, 4)
            updated[tgt] = min(1.0, round(max(updated[tgt], mitigated_direct[tgt] + incoming_cascade), 4))
        total_scores = updated
    return total_scores


def evaluate_kritis_network(
    donau_cm: int,
    inn_cm: int,
    ilz_cm: int,
    mitigations: Optional[Dict[str, float]] = None,
    db_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Evaluate direct and cascading KRITIS infrastructure risk across Passau.

    Args:
        donau_cm: Raw Passau/Donau water level (cm).
        inn_cm: Passau Marienbrücke/Inn water level (cm).
        ilz_cm: Kalteneck/Ilz tributary water level (cm).
        mitigations: Optional dict mapping asset_id -> protection_reduction in [0, 0.70]
            applied to direct exposure before dependency cascade propagation.
    """
    mitigations = mitigations or {}
    confluence = compute_confluence_backwater(donau_cm, inn_cm, ilz_cm)
    effective_levels = {
        "PASSAU_DONAU": confluence["effective_donau_cm"],
        "PASSAU_INN": inn_cm,
        "KALTENECK_ILZ": ilz_cm,
    }

    conn = get_connection(db_path)
    try:
        assets = [dict(r) for r in conn.execute("SELECT * FROM kritis_assets").fetchall()]
        deps = [dict(r) for r in conn.execute("SELECT * FROM kritis_dependencies").fetchall()]
    finally:
        conn.close()

    direct_scores: Dict[str, float] = {}
    mitigated_direct: Dict[str, float] = {}
    asset_map: Dict[str, Dict[str, Any]] = {}

    for a in assets:
        aid = a["asset_id"]
        lvl = effective_levels[a["river_ref"]]
        raw_direct = _piecewise_direct_exposure(lvl, a["warn_cm"], a["critical_cm"], a["fail_cm"])
        eff_direct = mitigated_exposure(raw_direct, mitigations.get(aid, 0.0), lvl, a["fail_cm"])
        direct_scores[aid] = raw_direct
        mitigated_direct[aid] = eff_direct
        asset_map[aid] = a

    total_scores = propagate_cascade(mitigated_direct, deps)
    cascade_drivers: Dict[str, List[Dict[str, Any]]] = {aid: [] for aid in asset_map}

    for dep in deps:
        src = dep["source_id"]
        tgt = dep["target_id"]
        w = float(dep["weight"])
        src_stress = max(0.0, total_scores[src] - 0.15) / 0.85
        contribution = round(0.45 * w * src_stress, 4)
        if contribution >= 0.05:
            cascade_drivers[tgt].append(
                {
                    "source_id": src,
                    "source_name": asset_map[src]["name"],
                    "relation": dep["relation"],
                    "cascade_contribution": contribution,
                }
            )

    nodes_out: List[Dict[str, Any]] = []
    critical_count = 0
    high_count = 0
    total_pop_at_risk = 0

    for aid, a in asset_map.items():
        lvl = effective_levels[a["river_ref"]]
        direct = direct_scores[aid]
        eff_direct = mitigated_direct[aid]
        total = total_scores[aid]
        cascade_delta = round(max(0.0, total - eff_direct), 4)
        band = _risk_band(total)
        if band == "CRITICAL":
            critical_count += 1
        elif band == "HIGH":
            high_count += 1
        if total >= 0.35:
            total_pop_at_risk += int(round(a["population_exposed"] * total))

        nodes_out.append(
            {
                "asset_id": aid,
                "name": a["name"],
                "sector": a["sector"],
                "kritis_tier": a["kritis_tier"],
                "river_ref": a["river_ref"],
                "ref_level_cm": lvl,
                "lat": a["lat"],
                "lon": a["lon"],
                "thresholds": {
                    "warn_cm": a["warn_cm"],
                    "critical_cm": a["critical_cm"],
                    "fail_cm": a["fail_cm"],
                },
                "direct_risk": direct,
                "mitigated_direct_risk": eff_direct,
                "cascade_risk_added": cascade_delta,
                "total_risk": total,
                "risk_band": band,
                "population_exposed": a["population_exposed"],
                "protectable": bool(a["protectable"]),
                "resources_needed": {
                    "barrier_m": a["barrier_need_m"],
                    "pumps": a["pump_need"],
                    "sandbag_pallets": a["sandbag_need"],
                    "crews": a["crew_need"],
                },
                "cascade_drivers": sorted(
                    cascade_drivers[aid], key=lambda d: d["cascade_contribution"], reverse=True
                ),
            }
        )

    nodes_out.sort(key=lambda n: n["total_risk"], reverse=True)
    mean_risk = round(sum(n["total_risk"] for n in nodes_out) / max(1, len(nodes_out)), 4)

    bridge_ids = {"SCHANZLBRUECKE", "LUITPOLDBRUECKE", "MARIENBRUECKE_INN"}
    bridge_status = [
        {
            "asset_id": n["asset_id"],
            "name": n["name"],
            "total_risk": n["total_risk"],
            "risk_band": n["risk_band"],
            "status": (
                "GESPERRT / UNPASSIERBAR"
                if n["total_risk"] >= 0.78
                else "EINGESCHRÄNKT (VORSPERRUNG)"
                if n["total_risk"] >= 0.45
                else "BEFAHRBAR"
            ),
        }
        for n in nodes_out
        if n["asset_id"] in bridge_ids
    ]

    edges_out = [
        {
            "source": d["source_id"],
            "target": d["target_id"],
            "relation": d["relation"],
            "weight": d["weight"],
            "active_stress": round(
                max(0.0, total_scores[d["source_id"]] - 0.15) / 0.85 * float(d["weight"]), 4
            ),
        }
        for d in deps
    ]

    return {
        "summary": {
            "total_assets": len(nodes_out),
            "critical_assets": critical_count,
            "high_risk_assets": high_count,
            "mean_kritis_risk": mean_risk,
            "weighted_population_affected": total_pop_at_risk,
            "effective_donau_cm": confluence["effective_donau_cm"],
        },
        "nodes": nodes_out,
        "edges": edges_out,
        "bridges": bridge_status,
    }
