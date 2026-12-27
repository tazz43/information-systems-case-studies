#!/usr/bin/env python3
"""
Munich Airport (MUC) A-CDM turnaround & EU 261/2004 exposure model  (v2)

What changed vs. v1
-------------------
v1 read a hand-typed column ("acdm_sim_saved_min") and reported the result as a finding.
v2 DERIVES the A-CDM benefit from one explicit mechanism, so every assumption is visible:

    If a flight misses its TOBT update, it loses its TSAT slot and is re-sequenced.
    That costs P minutes (the "re-sequencing penalty").
    A-CDM discipline recovers a fraction r of it.      recovery R = r * P   (missed-TOBT flights only)

It then reports
  1. scenario results (conservative / base / optimistic),
  2. a BREAK-EVEN analysis (how many minutes must be recovered?)  <- needs no assumption about P or r,
  3. a Monte Carlo sensitivity run (uncertain P, r, and delay noise),
and it applies the EU 261 rules more carefully (intra-EU band, CJEU C-315/15 subtraction).

Standard library only (csv, json, math, random, pathlib).  Run:  python3 analyze_turnarounds.py
"""

import csv
import json
import math
import random
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "data" / "muc_turnaround_wave.csv"
AIRPORTS_PATH = BASE_DIR / "data" / "airports.csv"
OUT_JSON = BASE_DIR / "data" / "muc_summary.json"

THRESHOLD_MIN = 180            # Reg. 261/2004 + CJEU Sturgeon (C-402/07): arrival delay >= 3 h
CONNECTION_RISK_MIN = 45       # PROXY (assumption): delay at which connecting pax are "at risk"

# name: (re-sequencing penalty P in minutes, fraction r recovered).  ALL THREE ARE ASSUMPTIONS.
SCENARIOS = {
    "conservative": (15, 0.50),   # R = 7.5 min
    "base":         (20, 0.75),   # R = 15 min
    "optimistic":   (25, 1.00),   # R = 25 min
}

# Network benchmark from EUROCONTROL CODA Digest 2023 (see docs/05) -- used only as a reality check.
CODA_2023 = {"avg_arrival_delay_min": 16.1, "avg_delay_per_flight_min": 17.5,
             "reactionary_share": 0.46, "departure_punctuality_15min": 0.679}


# ----------------------------------------------------------------------------- EU 261 rules
def eu261_tier(distance_km: float, intra_eu: bool) -> int:
    """Art. 7(1): EUR 250 (<=1500 km) / 400 (intra-EU >1500 km, or other 1500-3500 km) / 600 (rest)."""
    if distance_km <= 1500:
        return 250
    if intra_eu or distance_km <= 3500:
        return 400
    return 600


def is_liable(arrival_delay_min: float, extraordinary_min: float) -> bool:
    """3-hour test AFTER subtracting delay caused by extraordinary circumstances (CJEU C-315/15 Peskova)."""
    return (arrival_delay_min - extraordinary_min) >= THRESHOLD_MIN


# ----------------------------------------------------------------------------- loading
def load_flights(csv_path: Path = CSV_PATH):
    flights = []
    with csv_path.open("r", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            flights.append({
                "flight_id": r["flight_id"], "route": r["route"], "terminal": r["terminal"],
                "distance_km": int(r["distance_km"]), "intra_eu": r["intra_eu"] == "yes",
                "pax": int(r["pax_total"]), "conn_pax": int(r["pax_connecting"]),
                "tobt_missed": r["tobt_updated_on_time"].strip().lower() == "no",
                "turn_delay": int(r["turnaround_delay_min"]), "code": r["iata_delay_code"],
                "category": r["delay_category"], "exempt": r["extraordinary_exempt"] == "yes",
                "extra_min": int(r["extraordinary_min"]), "arr": int(r["arrival_delay_min"]),
            })
    return flights


def haversine_km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(h))


def validate_distances(flights, airports_path: Path = AIRPORTS_PATH):
    """Cross-check the CSV distances against great-circle distance and flag any tier change."""
    with airports_path.open(encoding="utf-8") as fh:
        ap = {r["iata"]: (float(r["lat"]), float(r["lon"])) for r in csv.DictReader(fh)}
    out = []
    for f in flights:
        gc = haversine_km(ap["MUC"], ap[f["route"].split("-")[1]])
        out.append({"flight_id": f["flight_id"], "csv_km": f["distance_km"], "great_circle_km": round(gc),
                    "tier_changes": eu261_tier(gc, f["intra_eu"]) != eu261_tier(f["distance_km"], f["intra_eu"])})
    return out


# ----------------------------------------------------------------------------- core evaluation
def recovery_for(f, penalty_min: float, fraction: float) -> float:
    """Minutes A-CDM recovers on this flight: only flights that missed TOBT carried the penalty."""
    if not f["tobt_missed"]:
        return 0.0
    return min(penalty_min * fraction, max(0.0, f["arr"] - f["extra_min"]))


def evaluate(flights, recovery):
    """recovery: callable(flight) -> minutes recovered.  Returns As-Is and To-Be KPIs."""
    res = {"flights": len(flights), "asis_eur": 0, "asis_flights": 0, "tobe_eur": 0, "tobe_flights": 0,
           "asis_delay": 0.0, "tobe_delay": 0.0, "asis_conn_risk": 0, "tobe_conn_risk": 0,
           "cleared": [], "still_liable": []}
    for f in flights:
        tier = eu261_tier(f["distance_km"], f["intra_eu"])
        tobe = max(0.0, f["arr"] - recovery(f))
        res["asis_delay"] += f["arr"]
        res["tobe_delay"] += tobe
        if f["arr"] >= CONNECTION_RISK_MIN:
            res["asis_conn_risk"] += f["conn_pax"]
        if tobe >= CONNECTION_RISK_MIN:
            res["tobe_conn_risk"] += f["conn_pax"]
        a, b = is_liable(f["arr"], f["extra_min"]), is_liable(tobe, f["extra_min"])
        if a:
            res["asis_flights"] += 1
            res["asis_eur"] += f["pax"] * tier
        if b:
            res["tobe_flights"] += 1
            res["tobe_eur"] += f["pax"] * tier
            res["still_liable"].append(f["flight_id"])
        if a and not b:
            res["cleared"].append(f["flight_id"])
    n = len(flights)
    res["asis_delay"] = round(res["asis_delay"] / n, 1)
    res["tobe_delay"] = round(res["tobe_delay"] / n, 1)
    res["saving_eur"] = res["asis_eur"] - res["tobe_eur"]
    return res


def scenario_results(flights):
    out = {}
    for name, (p, r) in SCENARIOS.items():
        e = evaluate(flights, lambda f, p=p, r=r: recovery_for(f, p, r))
        e.update({"penalty_min": p, "fraction": r, "recovery_min": p * r})
        out[name] = e
    return out


# ----------------------------------------------------------------------------- break-even
def break_even(flights):
    """Per-flight minutes needed to drop below the 180-min cliff, and exposure as a function of uniform recovery R."""
    needs = []
    for f in flights:
        if is_liable(f["arr"], f["extra_min"]):
            needs.append({"flight_id": f["flight_id"], "route": f["route"],
                          "arrival_delay_min": f["arr"],
                          "minutes_needed": f["arr"] - f["extra_min"] - (THRESHOLD_MIN - 1),
                          "tobt_missed": f["tobt_missed"],
                          "exposure_eur": f["pax"] * eu261_tier(f["distance_km"], f["intra_eu"])})
    needs.sort(key=lambda d: d["minutes_needed"])
    curve = []
    for R in range(0, 41):
        e = evaluate(flights, lambda f, R=R: recovery_for(f, R, 1.0))   # uniform recovery of R minutes
        curve.append({"recovery_min": R, "exposure_eur": e["tobe_eur"], "liable_flights": e["tobe_flights"]})
    full = next((c["recovery_min"] for c in curve if c["exposure_eur"] == 0), None)
    return {"per_flight": needs, "curve": curve, "min_recovery_for_zero_exposure_min": full,
            "all_liable_flights_missed_tobt": all(n["tobt_missed"] for n in needs)}


# ----------------------------------------------------------------------------- Monte Carlo
def tri(rng, lo, hi, mode):
    return rng.triangular(lo, hi, mode)


def monte_carlo(flights, runs=10_000, seed=261, noise_sd=8.0):
    """Uncertainty: per-flight penalty P_i ~ Triangular(10,30; mode 20), run-level fraction r ~ U(0.5,1.0),
    and the SAME N(0, noise_sd) perturbation of every flight's arrival delay in As-Is and To-Be
    (so the paired difference is the A-CDM effect).  Tests the "flights were hand-placed at the cliff" critique."""
    rng = random.Random(seed)
    saved, asis, tobe = [], [], []
    for _ in range(runs):
        r = rng.uniform(0.5, 1.0)
        a_eur = b_eur = 0
        for f in flights:
            arr = max(0, round(f["arr"] + rng.gauss(0, noise_sd)))
            rec = min(tri(rng, 10, 30, 20) * r, max(0, arr - f["extra_min"])) if f["tobt_missed"] else 0
            tier = eu261_tier(f["distance_km"], f["intra_eu"])
            if is_liable(arr, f["extra_min"]):
                a_eur += f["pax"] * tier
            if is_liable(arr - rec, f["extra_min"]):
                b_eur += f["pax"] * tier
        asis.append(a_eur); tobe.append(b_eur); saved.append(a_eur - b_eur)

    def pct(xs, q):
        s = sorted(xs)
        return s[min(len(s) - 1, int(q * len(s)))]

    return {"runs": runs, "seed": seed, "noise_sd_min": noise_sd,
            "asis_eur": {"mean": round(sum(asis) / runs), "p10": pct(asis, .10), "p50": pct(asis, .50), "p90": pct(asis, .90)},
            "tobe_eur": {"mean": round(sum(tobe) / runs), "p10": pct(tobe, .10), "p50": pct(tobe, .50), "p90": pct(tobe, .90)},
            "saving_eur": {"mean": round(sum(saved) / runs), "p10": pct(saved, .10), "p50": pct(saved, .50), "p90": pct(saved, .90)},
            "share_of_exposure_removed": round(sum(saved) / max(1, sum(asis)), 3),
            "prob_tobe_exposure_zero": round(sum(1 for x in tobe if x == 0) / runs, 3)}


# ----------------------------------------------------------------------------- pareto & summary
def pareto(flights):
    b = {}
    for f in flights:
        if f["code"] != "0":
            d = b.setdefault(f["code"], {"code": f["code"], "category": f["category"], "count": 0, "total_delay_min": 0})
            d["count"] += 1
            d["total_delay_min"] += f["turn_delay"]
    return sorted(b.values(), key=lambda d: d["total_delay_min"], reverse=True)


def analyze_wave(csv_path: Path = CSV_PATH) -> dict:
    flights = load_flights(csv_path)
    n = len(flights)
    scen = scenario_results(flights)
    asis = evaluate(flights, lambda f: 0)
    mean_arr = round(sum(f["arr"] for f in flights) / n, 1)
    return {
        "meta": {"data_status": "SYNTHETIC stress-test wave - not real MUC operations data. See docs/05.",
                 "threshold_min": THRESHOLD_MIN, "connection_risk_proxy_min": CONNECTION_RISK_MIN},
        "total_flights": n,
        "missed_tobt_updates": sum(f["tobt_missed"] for f in flights),
        "mean_arrival_delay_min": mean_arr,
        "benchmark_check": {"coda_2023": CODA_2023,
                            "wave_mean_arrival_delay_vs_network": round(mean_arr / CODA_2023["avg_arrival_delay_min"], 1)},
        "as_is": {"liable_flights": asis["asis_flights"], "exposure_eur": asis["asis_eur"],
                  "connecting_pax_at_risk": asis["asis_conn_risk"],
                  "liable_flight_ids": [f["flight_id"] for f in flights if is_liable(f["arr"], f["extra_min"])]},
        "scenarios": {k: {"penalty_min": v["penalty_min"], "fraction": v["fraction"], "recovery_min": v["recovery_min"],
                          "mean_arrival_delay_min": v["tobe_delay"], "liable_flights": v["tobe_flights"],
                          "exposure_eur": v["tobe_eur"], "saving_eur": v["saving_eur"],
                          "connecting_pax_at_risk": v["tobe_conn_risk"],
                          "cleared": v["cleared"], "still_liable": v["still_liable"]} for k, v in scen.items()},
        "break_even": break_even(flights),
        "monte_carlo": monte_carlo(flights),
        "distance_validation": validate_distances(flights),
        "delay_pareto": pareto(flights),
    }


if __name__ == "__main__":
    s = analyze_wave()
    OUT_JSON.write_text(json.dumps(s, indent=2), encoding="utf-8")
    print("=== MUC A-CDM turnaround & EU 261/2004 model (v2) ===")
    print(f"Data status                : {s['meta']['data_status']}")
    print(f"Flights / missed TOBT      : {s['total_flights']} / {s['missed_tobt_updates']}")
    print(f"Mean arrival delay         : {s['mean_arrival_delay_min']} min  "
          f"({s['benchmark_check']['wave_mean_arrival_delay_vs_network']}x the 2023 network average of 16.1 min)")
    print(f"As-Is EU 261 exposure      : {s['as_is']['liable_flights']} flights, EUR {s['as_is']['exposure_eur']:,}")
    for k, v in s["scenarios"].items():
        print(f"  {k:12} R={v['recovery_min']:>4} min -> {v['liable_flights']} flights, EUR {v['exposure_eur']:>9,}  "
              f"(saves EUR {v['saving_eur']:,}; still liable: {v['still_liable'] or '-'})")
    be = s["break_even"]
    print(f"Break-even recovery        : {be['min_recovery_for_zero_exposure_min']} min removes ALL exposure")
    mc = s["monte_carlo"]
    print(f"Monte Carlo ({mc['runs']:,} runs)  : saving mean EUR {mc['saving_eur']['mean']:,} "
          f"[P10 {mc['saving_eur']['p10']:,} - P90 {mc['saving_eur']['p90']:,}], "
          f"{mc['share_of_exposure_removed']:.0%} of exposure removed, P(zero left) = {mc['prob_tobe_exposure_zero']:.0%}")
    flips = [d["flight_id"] for d in s["distance_validation"] if d["tier_changes"]]
    print(f"Distance check             : {'tier changes for ' + ', '.join(flips) if flips else 'all 20 flight distances consistent with great-circle tiers'}")
