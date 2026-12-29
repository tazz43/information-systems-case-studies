"""Executive Lagebericht (Incident & IS Conformance Briefing) generator."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from .hydrology import evaluate_hydrology
from .kritis_graph import evaluate_kritis_network
from .optimizer import optimize_resource_dispatch
from .process_mining import run_process_mining


def build_executive_briefing(
    donau_cm: int,
    inn_cm: int,
    ilz_cm: int,
    budget_barrier_m: int = 800,
    budget_pumps: int = 18,
    budget_sandbag_pallets: int = 180,
    budget_crews: int = 18,
    db_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Assemble full analytical payload + formatted Markdown incident briefing."""
    hydro = evaluate_hydrology(donau_cm, inn_cm, ilz_cm, db_path=db_path)
    kritis = evaluate_kritis_network(donau_cm, inn_cm, ilz_cm, db_path=db_path)
    opt = optimize_resource_dispatch(
        donau_cm,
        inn_cm,
        ilz_cm,
        budget_barrier_m=budget_barrier_m,
        budget_pumps=budget_pumps,
        budget_sandbag_pallets=budget_sandbag_pallets,
        budget_crews=budget_crews,
        db_path=db_path,
    )
    pm = run_process_mining(db_path=db_path)

    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    conf = hydro["confluence"]
    comp = opt["comparison"]

    lines = [
        "# Dreiflüsse-Leitstand: Katastrophenschutz & IS Lagebericht (Passau)",
        f"**Generated:** {generated_at}  ",
        f"**Overall Alert State:** {hydro['overall_status_label']}  ",
        f"**Katastrophenfall Advised:** {'YES (Meldestufe 4 reached at an official gauge)' if hydro['katastrophenfall_advised'] else 'NO'}",
        "",
        "## 1. Hydrological Confluence Assessment (Donau + Inn + Ilz)",
        f"- **Passau / Donau (WSV 10091008):** **{donau_cm} cm** measured. The asset-risk model uses {conf['effective_donau_cm']} cm (+{conf['total_backwater_boost_cm']} cm assumed confluence allowance)",
        f"- **Passau Marienbrücke / Inn:** {inn_cm} cm",
        f"- **Kalteneck / Ilz:** {ilz_cm} cm",
        f"- **Shipping Status (HSW 780 cm):** {'SUSPENDED' if hydro['hsw_shipping_suspended'] else 'OPEN'}",
        "",
        "### Active Official HND/LfU Impact Marks",
    ]
    if hydro["triggered_marks"]:
        for m in hydro["triggered_marks"]:
            lines.append(f"- **{m['threshold_cm']} cm ({m['code']}):** {m['label']}")
    else:
        lines.append("- None triggered (below 630 cm advisory mark).")

    lines.extend(
        [
            "",
            "## 2. KRITIS Infrastructure & Bridge Status",
            f"- **Critical Assets:** {kritis['summary']['critical_assets']} | **High-Risk Assets:** {kritis['summary']['high_risk_assets']}",
            f"- **Mean Network Risk Index:** {kritis['summary']['mean_kritis_risk']:.2f} | **Exposure Points:** {kritis['summary']['weighted_population_affected']:,}",
            "",
            "| Bridge / Corridor | Risk Score | Status |",
            "|---|---:|---|",
        ]
    )
    for b in kritis["bridges"]:
        lines.append(f"| {b['name']} | {b['total_risk']:.2f} ({b['risk_band']}) | {b['status']} |")

    lines.extend(
        [
            "",
            "## 3. Prescriptive Resource Allocation Plan (Exact Search over the Risk Model)",
            f"- **Unprotected Mean KRITIS Risk:** {comp['unprotected_mean_risk']:.3f}",
            f"- **Simple Rules, Mean Risk:** alphabetical {comp['naive_dispatch_mean_risk']:.3f}, highest direct risk first {comp['worst_first_mean_risk']:.3f}, most important first {comp['importance_first_mean_risk']:.3f}",
            f"- **Optimized Dispatch Mean Risk:** {comp['optimized_mean_risk']:.3f} (**-{comp['risk_reduction_vs_unprotected_pct']}%** vs. unprotected)",
            f"- **Importance-Weighted Risk Cut (the objective):** optimizer {comp['weighted_risk_cut_optimized_pct']}%, most important first {comp['weighted_risk_cut_importance_first_pct']}%, alphabetical {comp['weighted_risk_cut_naive_pct']}%, highest risk first {comp['weighted_risk_cut_worst_first_pct']}%",
            "",
            "| Rank | Sector / Asset | Barriers (m) | Pumps | Sandbags | Crews | Contribution |",
            "|---:|---|---:|---:|---:|---:|---:|",
        ]
    )
    if opt["dispatch_sequence"]:
        for d in opt["dispatch_sequence"]:
            lines.append(
                f"| {d['priority_rank']} | {d['name']} | {d['barrier_m']} | {d['pumps']} | {d['sandbag_pallets']} | {d['crews']} | {d['utility']} |"
            )
    else:
        lines.append("| - | No protectable assets currently exceed activation threshold | 0 | 0 | 0 | 0 | 0 |")

    lines.extend(
        [
            "",
            "## 4. BPMN Crisis-Workflow Process Mining Audit (Synthetic Benchmark Log)",
            f"- **Cases Analyzed:** {pm['kpis']['total_cases']} | **Variants:** {pm['kpis']['variant_count']}",
            f"- **Structural BPMN Conformance:** {pm['kpis']['structural_conformance_pct']}% | **Mean Fitness Score:** {pm['kpis']['mean_fitness_pct']}%",
            f"- **Total SLA Breaches:** {pm['kpis']['total_sla_breaches']} | **Mean End-to-End Cycle Time:** {pm['kpis']['mean_end_to_end_min']} min",
            "",
            "### Top IS Redesign Recommendations",
        ]
    )
    for r in pm["recommendations"]:
        lines.append(f"- **{r['title']}:** {r['evidence']} *Impact:* {r['expected_impact']}")

    markdown = "\n".join(lines)
    return {
        "generated_at": generated_at,
        "markdown": markdown,
        "hydrology": hydro,
        "kritis": kritis,
        "optimization": opt,
        "process_mining_kpis": pm["kpis"],
    }
