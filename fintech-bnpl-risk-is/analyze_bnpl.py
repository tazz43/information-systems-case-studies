#!/usr/bin/env python3
"""Risk-tiered BNPL checkout: how good must the risk score be before it pays? (standard library only)

A score with accuracy AUC, rejecting the riskiest share x of approved orders, catches the share x**a of defaults,
with a = (1 - AUC) / AUC (power-law CAP curve). AUC 0.5 catches x (random), AUC 1.0 catches everything.
Rejected shoppers are offered instant SEPA/card; only some complete, and that payment earns a much lower fee.
"""
import csv
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
CSV_PATH = BASE / "data" / "bnpl_checkout_cohorts.csv"
OUT_JSON = BASE / "data" / "bnpl_summary.json"

# name: (low, base, high) - all ASSUMED, see docs/03
PARAMS = {
    "auc": (0.65, 0.75, 0.85),                # accuracy of the risk score
    "completion": (0.45, 0.60, 0.75),         # rejected shoppers who pay by SEPA/card instead
    "step_up_margin": (0.002, 0.005, 0.008),  # margin on those payments
    "funding_rate": (0.03, 0.04, 0.06),       # yearly cost of financing open invoices
    "screening_eur": (0.10, 0.30, 0.50),      # cost of one real-time risk check
}
BASE_P = {k: v[1] for k, v in PARAMS.items()}
WORSE = {"funding_rate": 2, "screening_eur": 2}  # parameters where "high" is unfavourable
FINANCED_DAYS = 30


def load(path=CSV_PATH):
    with Path(path).open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return [{
        "id": r["segment_id"], "category": r["category"], "tier": r["customer_tier"],
        "orders": int(r["orders_monthly"]), "basket": float(r["avg_basket_eur"]), "fee": float(r["merchant_fee_pct"]) / 100,
        "approval": float(r["approval_pct"]) / 100, "default": float(r["default_rate_pct"]) / 100,
        "policy": float(r["policy_approval_pct"]) / 100,
    } for r in rows]


def caught(x, auc):
    return x ** ((1 - auc) / auc) if x > 0 else 0.0


def policy_reject(c):
    return 1 - c["policy"] / c["approval"]


def best_reject(c, p):
    """Rejection share that maximises this cohort's contribution."""
    a = (1 - p["auc"]) / p["auc"]
    kept_margin = c["fee"] - p["funding_rate"] * FINANCED_DAYS / 365 - p["completion"] * p["step_up_margin"]
    return 1.0 if kept_margin <= 0 else min(1.0, (c["default"] * a / kept_margin) ** (1 / (1 - a)))


def cohort(c, x, p, screened=True):
    volume = c["orders"] * c["approval"] * c["basket"]
    bnpl, step = volume * (1 - x), volume * x * p["completion"]
    loss = volume * c["default"] * (1 - caught(x, p["auc"]))
    funding = bnpl * p["funding_rate"] * FINANCED_DAYS / 365
    screening = c["orders"] * p["screening_eur"] if screened else 0.0
    return {"bnpl": bnpl, "step": step, "lost_sales": volume - bnpl - step, "loss": loss, "fees": bnpl * c["fee"],
            "step_margin": step * p["step_up_margin"], "funding": funding, "screening": screening,
            "net": bnpl * c["fee"] + step * p["step_up_margin"] - loss - funding - screening}


def portfolio(cohorts, how, p=BASE_P):
    """how: 'none' (approve fast), 'policy' (fixed approval targets), 'best' (optimal threshold per cohort)."""
    tot = {}
    for c in cohorts:
        x = 0.0 if how == "none" else policy_reject(c) if how == "policy" else best_reject(c, p)
        for k, v in cohort(c, x, p, how != "none").items():
            tot[k] = tot.get(k, 0.0) + v
    return tot


def break_even_auc(cohorts, how, target=0.0):
    lo, hi = 0.501, 0.999
    f = lambda auc: portfolio(cohorts, how, {**BASE_P, "auc": auc})["net"] - target
    if f(hi) < 0:
        return None
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if f(mid) >= 0 else (mid, hi)
    return round(hi, 3)


def analyze(cohorts=None):
    co = cohorts or load()
    rnd = lambda d: {k: round(v) for k, v in d.items()}
    asis = portfolio(co, "none")
    base = {h: portfolio(co, h) for h in ("policy", "best")}
    scen = {}
    for name, i in (("conservative", 0), ("base", 1), ("optimistic", 2)):
        p = {k: v[2 - i if k in WORSE else i] for k, v in PARAMS.items()}
        scen[name] = {h: round(portfolio(co, h, p)["net"]) for h in ("none", "policy", "best")}
    sens = []
    for k, (lo, _, hi) in PARAMS.items():
        a, b = (portfolio(co, "policy", {**BASE_P, k: v})["net"] for v in (lo, hi))
        sens.append({"param": k, "low": round(a), "high": round(b), "swing": round(abs(b - a))})
    return {
        "cohorts": len(co), "monthly_orders": sum(c["orders"] for c in co), "params": PARAMS,
        "as_is": rnd(asis), "policy": rnd(base["policy"]), "best": rnd(base["best"]),
        "loss_reduction_pct": {h: round(100 * (1 - base[h]["loss"] / asis["loss"]), 1) for h in base},
        "break_even_auc_policy": break_even_auc(co, "policy"),
        "break_even_auc_best": break_even_auc(co, "best"),
        "auc_where_policy_beats_as_is": break_even_auc(co, "policy", asis["net"]),
        "scenarios": scen, "sensitivity": sorted(sens, key=lambda s: -s["swing"]),
        "best_reject_pct": {c["id"]: round(100 * best_reject(c, BASE_P)) for c in co},
    }


if __name__ == "__main__":
    res = analyze()
    OUT_JSON.write_text(json.dumps(res, indent=2), encoding="utf-8")
    for k, v in res.items():
        if k != "params":
            print(f"{k}: {v}")
