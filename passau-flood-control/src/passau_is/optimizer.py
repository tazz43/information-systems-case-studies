"""Exact constrained emergency resource allocation optimizer for Passau KRITIS sectors."""

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .kritis_graph import evaluate_kritis_network, mitigated_exposure, propagate_cascade

TIER_WEIGHT = {
    "Critical": 1.35,
    "High": 1.0,
}
RESOURCES = ("barrier_m", "pumps", "sandbag_pallets", "crews")


def asset_weight(node: Dict[str, Any]) -> float:
    """Importance of an asset: KRITIS tier times (0.4 + catchment / 10,000)."""
    return TIER_WEIGHT.get(node["kritis_tier"], 1.0) * (0.4 + node["population_exposed"] / 10000.0)


def optimize_resource_dispatch(
    donau_cm: int,
    inn_cm: int,
    ilz_cm: int,
    budget_barrier_m: int = 800,
    budget_pumps: int = 18,
    budget_sandbag_pallets: int = 180,
    budget_crews: int = 18,
    db_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Choose which sectors receive their full protection package.

    Minimises the importance-weighted total risk of the whole network AFTER cascades, subject to
    barrier, pump, sandbag and crew limits. Every feasible plan that cannot be extended is scored
    with the same cascade model the cockpit shows, so the result is the true optimum of that model.
    It is compared with three simple rules that fill up the same budget in a fixed order: alphabetical,
    highest direct risk first, and most important asset first (the strongest of the three).
    """
    baseline_network = evaluate_kritis_network(donau_cm, inn_cm, ilz_cm, db_path=db_path)
    nodes = baseline_network["nodes"]
    deps = [
        {"source_id": e["source"], "target_id": e["target"], "weight": e["weight"]}
        for e in baseline_network["edges"]
    ]
    weights = {n["asset_id"]: asset_weight(n) for n in nodes}
    direct = {n["asset_id"]: n["direct_risk"] for n in nodes}

    candidates: List[Dict[str, Any]] = []
    for n in nodes:
        if not n["protectable"] or n["direct_risk"] < 0.12:
            continue
        # Up to 62% direct risk reduction when fully equipped, less once water is above the design level
        protection_factor = 0.62 if n["ref_level_cm"] <= n["thresholds"]["fail_cm"] + 60 else 0.34
        candidates.append(
            {
                "asset_id": n["asset_id"],
                "name": n["name"],
                "sector": n["sector"],
                "kritis_tier": n["kritis_tier"],
                "direct_risk": n["direct_risk"],
                "total_risk": n["total_risk"],
                "population_exposed": n["population_exposed"],
                "protection_factor": protection_factor,
                "protected_direct": mitigated_exposure(
                    n["direct_risk"], protection_factor, n["ref_level_cm"], n["thresholds"]["fail_cm"]
                ),
                **{r: int(n["resources_needed"][r]) for r in RESOURCES},
            }
        )
    candidates.sort(key=lambda c: c["asset_id"])
    n_cand = len(candidates)
    budget = (budget_barrier_m, budget_pumps, budget_sandbag_pallets, budget_crews)
    needs = [tuple(c[r] for r in RESOURCES) for c in candidates]

    def fits(idx: int, rem: Tuple[int, ...]) -> bool:
        return all(need <= left for need, left in zip(needs[idx], rem))

    def take(idx: int, rem: Tuple[int, ...]) -> Tuple[int, ...]:
        return tuple(left - need for need, left in zip(needs[idx], rem))

    def objective(chosen: Tuple[int, ...]) -> float:
        exposure = dict(direct)
        for i in chosen:
            exposure[candidates[i]["asset_id"]] = candidates[i]["protected_direct"]
        total = propagate_cascade(exposure, deps)
        return sum(weights[a] * total[a] for a in weights)

    best_score = objective(())
    base_score = best_score
    best_plan: Tuple[int, ...] = ()
    plans_scored = 0

    def search(idx: int, rem: Tuple[int, ...], chosen: Tuple[int, ...]) -> None:
        nonlocal best_score, best_plan, plans_scored
        if idx == n_cand:
            # More protection never raises risk, so plans with room for another sector can be skipped
            if any(i not in chosen and fits(i, rem) for i in range(n_cand)):
                return
            plans_scored += 1
            score = objective(chosen)
            if score < best_score - 1e-9:
                best_score, best_plan = score, chosen
            return
        if fits(idx, rem):
            search(idx + 1, take(idx, rem), chosen + (idx,))
        search(idx + 1, rem, chosen)

    search(0, budget, ())

    # Contribution of each selected sector: how much worse the plan gets without it
    for i in best_plan:
        without = tuple(j for j in best_plan if j != i)
        candidates[i]["utility"] = round(objective(without) - best_score, 2)
    selected_plans = sorted((candidates[i] for i in best_plan), key=lambda c: c["utility"], reverse=True)
    deferred_plans = [candidates[i] for i in range(n_cand) if i not in best_plan]

    def fill_in_order(order: List[int]) -> Tuple[int, ...]:
        rem, chosen = budget, []
        for i in order:
            if fits(i, rem):
                rem = take(i, rem)
                chosen.append(i)
        return tuple(chosen)

    def network_for(plan: Tuple[int, ...]) -> Dict[str, Any]:
        mitigations = {candidates[i]["asset_id"]: candidates[i]["protection_factor"] for i in plan}
        return evaluate_kritis_network(donau_cm, inn_cm, ilz_cm, mitigations=mitigations, db_path=db_path)

    naive_plan = fill_in_order(list(range(n_cand)))
    greedy_plan = fill_in_order(sorted(range(n_cand), key=lambda i: -candidates[i]["direct_risk"]))
    importance_plan = fill_in_order(sorted(range(n_cand), key=lambda i: -weights[candidates[i]["asset_id"]]))
    optimized_network = network_for(best_plan)
    naive_network = network_for(naive_plan)
    greedy_network = network_for(greedy_plan)
    importance_network = network_for(importance_plan)
    score_cut = lambda plan: round(100.0 * (1 - objective(plan) / base_score), 1) if base_score > 0 else 0.0

    used_barrier = sum(c["barrier_m"] for c in selected_plans)
    used_pumps = sum(c["pumps"] for c in selected_plans)
    used_sandbags = sum(c["sandbag_pallets"] for c in selected_plans)
    used_crews = sum(c["crews"] for c in selected_plans)

    base_mean = baseline_network["summary"]["mean_kritis_risk"]
    opt_mean = optimized_network["summary"]["mean_kritis_risk"]
    naive_mean = naive_network["summary"]["mean_kritis_risk"]

    base_pop = baseline_network["summary"]["weighted_population_affected"]
    opt_pop = optimized_network["summary"]["weighted_population_affected"]
    naive_pop = naive_network["summary"]["weighted_population_affected"]

    return {
        "inputs": {
            "donau_cm": donau_cm,
            "inn_cm": inn_cm,
            "ilz_cm": ilz_cm,
            "budget": {
                "barrier_m": budget_barrier_m,
                "pumps": budget_pumps,
                "sandbag_pallets": budget_sandbag_pallets,
                "crews": budget_crews,
            },
        },
        "utilization": {
            "barrier_m": {"used": used_barrier, "budget": budget_barrier_m},
            "pumps": {"used": used_pumps, "budget": budget_pumps},
            "sandbag_pallets": {"used": used_sandbags, "budget": budget_sandbag_pallets},
            "crews": {"used": used_crews, "budget": budget_crews},
        },
        "comparison": {
            "unprotected_mean_risk": base_mean,
            "naive_dispatch_mean_risk": naive_mean,
            "worst_first_mean_risk": greedy_network["summary"]["mean_kritis_risk"],
            "importance_first_mean_risk": importance_network["summary"]["mean_kritis_risk"],
            "optimized_mean_risk": opt_mean,
            "weighted_risk_cut_naive_pct": score_cut(naive_plan),
            "weighted_risk_cut_worst_first_pct": score_cut(greedy_plan),
            "weighted_risk_cut_importance_first_pct": score_cut(importance_plan),
            "weighted_risk_cut_optimized_pct": score_cut(best_plan),
            "importance_first_same_plan": set(importance_plan) == set(best_plan),
            "plans_scored": plans_scored,
            "risk_reduction_vs_unprotected_pct": round(
                100.0 * (base_mean - opt_mean) / max(0.0001, base_mean), 1
            )
            if base_mean > 0
            else 0.0,
            "extra_risk_reduction_vs_naive_pct": round(
                100.0 * (naive_mean - opt_mean) / max(0.0001, naive_mean), 1
            )
            if naive_mean > 0
            else 0.0,
            "unprotected_population_impacted": base_pop,
            "naive_population_impacted": naive_pop,
            "optimized_population_impacted": opt_pop,
            # Catchments overlap (one resident can depend on several assets), so this is NOT a head count
            "exposure_points_avoided": max(0, base_pop - opt_pop),
        },
        "dispatch_sequence": [
            {**plan, "priority_rank": idx}
            for idx, plan in enumerate(selected_plans, start=1)
        ],
        "deferred_sectors": deferred_plans,
        "optimized_kritis_summary": optimized_network["summary"],
        "optimized_nodes": optimized_network["nodes"],
    }
