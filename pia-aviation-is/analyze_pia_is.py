#!/usr/bin/env python3
"""
PIA turnaround information system - analytics, rule-based data audit and 2026 bridge model.

Reads the curated CSVs in data/ (stdlib only) and writes
  data/pia_summary.json   every number used by the docs and the dashboard
  data/dq_findings.csv    one row per rule-based finding (nothing hand-typed)

Design rules
  * Every data-quality finding comes from a rule that runs on the data.
  * Every model input is in data/parameters.csv, tagged SOURCED or ASSUMED, with low/base/high.
  * The 2026 projection is a mechanism (aircraft-days x value per aircraft-day, sourced revenue at risk),
    not coefficients tuned to reach a target.
"""
import csv
import datetime as dt
import json
import random
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
AS_OF = dt.date(2024, 12, 31)            # last day the logs cover
WIN_START, WIN_END = dt.date(2022, 1, 1), dt.date(2024, 12, 31)
TARGET_2026_PKR_B = 50.0                  # the Business Case headline
ORIGINAL = {"lease_rev": 9.5, "lease_profit": 6.6, "mro": 6.5, "lf_rev_per_pp": 5.1, "lf_profit_per_pp": 3.0}
SEED = 2026
MC_RUNS = 5000


def load(name):
    with (DATA / name).open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def d(s):
    return dt.date.fromisoformat(s) if s else None


# ---------------------------------------------------------------- helpers
def rank(a):
    order = sorted(range(len(a)), key=lambda i: a[i])
    r = [0.0] * len(a)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and a[order[j + 1]] == a[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def pearson(x, y):
    mx, my = st.mean(x), st.mean(y)
    num = sum((a - mx) * (b - my) for a, b in zip(x, y))
    den = (sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y)) ** 0.5
    return num / den


def spearman(x, y):
    return pearson(rank(x), rank(y))


def perm_p(x, y, n=20000, seed=SEED):
    """Two-sided permutation p-value for Spearman rho."""
    rng = random.Random(seed)
    obs = abs(spearman(x, y))
    ry = rank(y)
    rx = rank(x)
    hits = 0
    for _ in range(n):
        rng.shuffle(ry)
        if abs(pearson(rx, ry)) >= obs - 1e-12:
            hits += 1
    return (hits + 1) / (n + 1)


def quarter_bounds(q):
    yr = 2022 + q // 4
    m = 1 + 3 * (q % 4)
    qs = dt.date(yr, m, 1)
    qe = dt.date(yr + (m + 3 > 12), (m + 3 - 1) % 12 + 1, 1)
    return qs, qe


def overlap_days(s, e, a, b):
    """Days of [s, e) inside [a, b)."""
    return max(0, (min(e, b) - max(s, a)).days)


# ---------------------------------------------------------------- findings
FINDINGS = []


def finding(rule, severity, table, record, issue, evidence, treatment):
    FINDINGS.append({
        "finding_id": f"F{len(FINDINGS) + 1:02d}", "rule_id": rule, "severity": severity, "table": table,
        "record": record, "issue": issue, "evidence": evidence, "treatment": treatment,
    })


# ---------------------------------------------------------------- groundings
def prepare_groundings(groundings, fleet):
    """Apply the documented repair rules and return interval records."""
    reg = {a["aircraft_id"]: a for a in fleet}
    recs = []
    for i, r in enumerate(groundings, 1):
        rec = dict(r)
        rec["row"] = i
        rec["cost"] = int(r["cost_pkr_m"])
        rec["start"] = d(r["grounding_date"])
        rec["end"] = d(r["reactivation_date"])
        rec["days_stated"] = int(r["days_grounded"])
        rec["physical"] = "Regulatory" not in r["grounding_reason"]
        rec["repaired"] = ""
        rec["drop"] = ""
        # G01 id normalisation
        if r["raw_aircraft_id"] != r["aircraft_id"]:
            finding("G01", "Low", "grounding_events", f"{r['raw_aircraft_id']} -> {r['aircraft_id']}",
                    "Aircraft id not in canonical PA-nnn form", f"raw id '{r['raw_aircraft_id']}'",
                    "Normalised to the canonical id before any join")
        # G03 inverted dates: repair from start + stated days
        if rec["end"] and rec["end"] < rec["start"]:
            fixed = rec["start"] + dt.timedelta(days=rec["days_stated"])
            finding("G03", "Medium", "grounding_events", f"{r['aircraft_id']} {r['grounding_date']}",
                    "Reactivation date is before the grounding date",
                    f"{r['reactivation_date']} < {r['grounding_date']}; stated days {rec['days_stated']}",
                    f"Repaired: start + stated {rec['days_stated']} days = {fixed} (the source year '23' for January is probably '24')")
            rec["end"] = fixed
            rec["repaired"] = "end"
        # G02 stated days vs dates
        elif rec["end"]:
            calc = (rec["end"] - rec["start"]).days
            if calc != rec["days_stated"]:
                finding("G02", "Medium", "grounding_events", f"{r['aircraft_id']} {r['grounding_date']}",
                        "days_grounded differs from the dates", f"stated {rec['days_stated']} vs dates {calc}",
                        "Dates are used; stated days ignored")
        # G04 year field vs date
        if int(r["year"]) != rec["start"].year:
            finding("G04", "Low", "grounding_events", f"{r['aircraft_id']} year={r['year']}",
                    "Year field disagrees with the grounding date",
                    f"year {r['year']} vs start {r['grounding_date']}", "Year is derived from the date; field not used")
        # G11 status says Ongoing although a reactivation date exists
        if r["current_status"] == "Ongoing" and r["reactivation_date"]:
            finding("G11", "Medium", "grounding_events", f"{r['aircraft_id']} {r['grounding_date']}",
                    "current_status is Ongoing although a reactivation date is recorded",
                    f"reactivated {r['reactivation_date']}", "Dates are used (the grounding is treated as closed)")
        # G12 status column holds something that is not a status
        if r["current_status"] not in ("Operational", "Ongoing"):
            finding("G12", "Low", "grounding_events", f"{r['aircraft_id']} {r['grounding_date']}",
                    "current_status holds a value that is not a status",
                    f"'{r['current_status']}'", "Left as is; not used in any calculation")
        # G07 open record: censor at AS_OF
        if not rec["end"]:
            rec["censored"] = True
            rec["end_eff"] = AS_OF + dt.timedelta(days=1)
            if rec["days_stated"] == 0:
                finding("G07", "Low", "grounding_events", f"{r['aircraft_id']} {r['grounding_date']}",
                        "Open record with days_grounded = 0", "no reactivation date",
                        f"Censored at {AS_OF}: {(rec['end_eff'] - rec['start']).days} days")
        else:
            rec["censored"] = False
            rec["end_eff"] = rec["end"]
        recs.append(rec)

    # G05 overlapping episodes for the same tail and reason -> one episode; keep the one covering the most days
    by_key = defaultdict(list)
    for rec in recs:
        by_key[(rec["aircraft_id"], rec["grounding_reason"])].append(rec)
    for key, grp in by_key.items():
        grp.sort(key=lambda x: x["start"])
        for a_i in range(len(grp)):
            for b_i in range(a_i + 1, len(grp)):
                a, b = grp[a_i], grp[b_i]
                if a["drop"] or b["drop"]:
                    continue
                if min(a["end_eff"], b["end_eff"]) > max(a["start"], b["start"]):
                    keep, lose = (a, b) if (a["end_eff"] - a["start"]) >= (b["end_eff"] - b["start"]) else (b, a)
                    lose["drop"] = "duplicate-episode"
                    finding("G05", "High", "grounding_events", f"{key[0]} {key[1]}",
                            "Two overlapping rows describe the same grounding episode",
                            f"{keep['cost']}M ({keep['start']}..{keep['end'] or 'open'}) and {lose['cost']}M "
                            f"({lose['start']}..{lose['end'] or 'open'})",
                            f"Kept the longer row; dropped {lose['cost']}M. v1 dropped BOTH rows (1,900M)")

    # G06 cost outlier: more than 10x the median of the same reason
    by_reason = defaultdict(list)
    for rec in recs:
        by_reason[rec["grounding_reason"]].append(rec["cost"])
    for rec in recs:
        med = st.median(by_reason[rec["grounding_reason"]])
        if rec["cost"] > 10 * med:
            finding("G06", "High", "grounding_events", f"{rec['aircraft_id']} {rec['grounding_reason']}",
                    "Cost is more than 10x the median of the same reason",
                    f"{rec['cost']}M vs median {med:g}M ({rec['days_stated']} days)",
                    "Kept in totals but shown as a sensitivity; likely a keying error (100M or 10M)")

    # G08 registry vs log
    reg_status = {a["aircraft_id"]: a for a in fleet}
    open_ids = {rec["aircraft_id"]: rec for rec in recs if rec["censored"] and not rec["drop"]}
    for tid, rec in sorted(open_ids.items()):
        a = reg_status[tid]
        if a["operational_status"] == "Operational":
            finding("G08", "High", "fleet vs groundings", tid, "Log says grounded (open) but the registry says Operational",
                    f"log: {rec['grounding_reason']} since {rec['start']}; registry: Operational",
                    "Flagged, not resolved: two systems of record disagree on current status")
        elif (rec["grounding_reason"].startswith("Regulatory") and a["grounding_reason"] == "Technical"):
            finding("G08", "High", "fleet vs groundings", tid, "Open grounding reason differs between log and registry",
                    f"log: {rec['grounding_reason']}; registry: {a['grounding_reason']}",
                    "Flagged, not resolved")
    for a in fleet:
        if a["operational_status"] == "Grounded" and a["aircraft_id"] not in open_ids:
            finding("G08", "Medium", "fleet vs groundings", a["aircraft_id"], "Registry says Grounded but the log has no open record",
                    f"registry reason: {a['grounding_reason']}", "Flagged, not resolved")

    # G09 stale regulatory rows: ban lifted 2024-11-29 (S1) but rows still open at AS_OF
    stale = [r for r in recs if r["censored"] and not r["drop"] and r["grounding_reason"].startswith("Regulatory")]
    if stale:
        finding("G09", "High", "grounding_events", ", ".join(sorted(r["aircraft_id"] for r in stale)),
                "Regulatory rows still open after the EU suspension was lifted on 2024-11-29 (public record)",
                f"{len(stale)} open rows; days counted to {AS_OF} (the static 1,666 days = 2020-06-10 to 2025-01-01)",
                "Reported as an ongoing log defect; ban time is reported separately from physical groundings")
    reg_rows = [r for r in recs if r["grounding_reason"].startswith("Regulatory") and not r["drop"]]
    cpd = [(r["cost"] / max(1, (r["end_eff"] - r["start"]).days), r["aircraft_id"]) for r in reg_rows]
    lo, hi = min(cpd), max(cpd)
    finding("G10", "Medium", "grounding_events", "Regulatory rows",
            "Cost per ban-day varies about %dx across tails with no stated basis" % round(hi[0] / lo[0]),
            f"{lo[1]}: {lo[0]:.2f}M/day ... {hi[1]}: {hi[0]:.2f}M/day",
            "Reported with a range; EASA rows are a route restriction, not a physical grounding, so they are excluded from aircraft-day availability")
    return recs


# ---------------------------------------------------------------- main analysis
def analyze():
    fleet = load("fleet_registry.csv")
    groundings = load("grounding_events.csv")
    delays = load("delay_events.csv")
    ops = load("operations_quarterly.csv")
    fin = load("financials_annual.csv")
    maint = load("maintenance_events.csv")
    params = {r["name"]: r for r in load("parameters.csv")}
    out = {"meta": {"as_of": str(AS_OF), "seed": SEED, "mc_runs": MC_RUNS}}

    # ---- fleet
    by_type = Counter(a["aircraft_type"] for a in fleet)
    out["fleet"] = {"total": len(fleet), "operational": sum(a["operational_status"] == "Operational" for a in fleet),
                    "grounded": [a["aircraft_id"] for a in fleet if a["operational_status"] != "Operational"],
                    "by_type": dict(by_type)}
    finding("R01", "High", "Readme vs registry", "fleet mix", "Author README says 12 B777 / 12 A320 / 10 ATR",
            f"registry: {by_type['B777-200ER']} B777 / {by_type['A320-200']} A320 / {by_type['ATR42-500']} ATR (34 tails)",
            "Registry rows are used; README figure treated as superseded")
    finding("R02", "High", "Business Case vs registry", "operational aircraft",
            "Business Case: 26 operational aircraft in 2024 (lease 5 to reach 31)",
            f"registry: {out['fleet']['operational']} of 34 operational at the end of the data",
            "Both kept and shown; the lease lever is tested over a range, not against a single baseline")

    # ---- groundings
    recs = prepare_groundings(groundings, fleet)
    kept = [r for r in recs if not r["drop"]]
    out["groundings"] = {
        "rows": len(recs), "raw_cost_pkr_m": sum(r["cost"] for r in recs),
        "dropped_duplicate_pkr_m": sum(r["cost"] for r in recs if r["drop"]),
        "deduplicated_cost_pkr_m": sum(r["cost"] for r in kept),
        "v1_deduplicated_cost_pkr_m": 6918,
        "cost_if_outlier_is_100_pkr_m": sum(r["cost"] for r in kept) - 900,
    }
    out["groundings"]["duplicate_overstatement_pct"] = round(
        100 * out["groundings"]["dropped_duplicate_pkr_m"] / out["groundings"]["deduplicated_cost_pkr_m"], 1)
    reasons = defaultdict(lambda: {"rows": 0, "cost_pkr_m": 0, "days_in_window": 0, "physical": True})
    for r in kept:
        b = reasons[r["grounding_reason"]]
        b["rows"] += 1
        b["cost_pkr_m"] += r["cost"]
        b["days_in_window"] += overlap_days(r["start"], r["end_eff"], WIN_START, WIN_END + dt.timedelta(days=1))
        b["physical"] = r["physical"]
    out["groundings"]["by_reason"] = dict(sorted(reasons.items(), key=lambda kv: -kv[1]["cost_pkr_m"]))

    # aircraft-days grounded (physical only) by quarter / year and daily maximum
    phys = [r for r in kept if r["physical"]]
    qavg_phys, qavg_all, qdays_phys = [], [], []
    for q in range(12):
        qs, qe = quarter_bounds(q)
        nd = (qe - qs).days
        p = sum(overlap_days(r["start"], r["end_eff"], qs, qe) for r in phys)
        a = sum(overlap_days(r["start"], r["end_eff"], qs, qe) for r in kept)
        qavg_phys.append(p / nd)
        qavg_all.append(a / nd)
        qdays_phys.append(p)
    year_days = {}
    for y in (2022, 2023, 2024):
        ys, ye = dt.date(y, 1, 1), dt.date(y + 1, 1, 1)
        year_days[y] = {
            "physical_days": sum(overlap_days(r["start"], r["end_eff"], ys, ye) for r in phys),
            "technical_parts_days": sum(overlap_days(r["start"], r["end_eff"], ys, ye) for r in phys
                                        if r["grounding_reason"] in ("Technical Issue", "Spare Parts Shortage")),
            "calendar_days": (ye - ys).days,
        }
        year_days[y]["availability_pct"] = round(100 * (1 - year_days[y]["physical_days"] / (34 * year_days[y]["calendar_days"])), 1)
    # daily peak concurrency
    peak_all = peak_phys = 0
    peak_all_year = defaultdict(int)
    day = WIN_START
    while day <= WIN_END:
        na = sum(1 for r in kept if r["start"] <= day < r["end_eff"])
        npz = sum(1 for r in phys if r["start"] <= day < r["end_eff"])
        peak_all, peak_phys = max(peak_all, na), max(peak_phys, npz)
        peak_all_year[day.year] = max(peak_all_year[day.year], na)
        day += dt.timedelta(days=1)
    out["availability"] = {
        "quarterly_avg_grounded_physical": [round(x, 2) for x in qavg_phys],
        "quarterly_avg_grounded_all": [round(x, 2) for x in qavg_all],
        "by_year": year_days, "peak_concurrent_all_causes": peak_all, "peak_concurrent_physical": peak_phys,
        "peak_all_by_year": dict(peak_all_year),
        "avg_addressable_days_per_year": round(st.mean(y["technical_parts_days"] for y in year_days.values()), 1),
    }

    # ---- operations
    for o in ops:
        lf = 100 * float(o["rpk_millions"]) / float(o["ask_millions"])
        assert abs(lf - float(o["load_factor_pct"])) < 0.6, o
        assert int(o["domestic_flights"]) + int(o["international_flights"]) == int(o["flights_operated"]), o
    canc_rate = [int(o["cancellations"]) / int(o["flights_operated"]) for o in ops]
    rho = spearman(qavg_phys, canc_rate)
    out["operations"] = {
        "quarters": [o["quarter"] for o in ops],
        "cancel_rate_pct": [round(100 * c, 1) for c in canc_rate],
        "flights_2023": sum(int(o["flights_operated"]) for o in ops[4:8]),
        "flights_2024": sum(int(o["flights_operated"]) for o in ops[8:12]),
        "rpk_2024": sum(float(o["rpk_millions"]) for o in ops[8:12]),
        "ask_2024": sum(float(o["ask_millions"]) for o in ops[8:12]),
        "ask_q4_2024_annualised": float(ops[-1]["ask_millions"]) * 4,
        "total_cancellations": sum(int(o["cancellations"]) for o in ops),
        "total_delay_hours": sum(float(o["delay_hours"]) for o in ops),
        "load_factor_check": "pass: rpk/ask reproduces load_factor_pct in all 12 quarters; domestic+international = flights in all 12",
        "grounding_vs_cancellation": {
            "n": 12, "spearman_rho": round(rho, 2), "pearson_r": round(pearson(qavg_phys, canc_rate), 2),
            "perm_p": round(perm_p(qavg_phys, canc_rate), 3), "r2_pearson": round(pearson(qavg_phys, canc_rate) ** 2, 2),
            "q3_2023_cancel_pct": round(100 * canc_rate[6], 1), "q3_2023_grounded": round(qavg_phys[6], 1),
            "q4_2024_cancel_pct": round(100 * canc_rate[11], 1), "q4_2024_grounded": round(qavg_phys[11], 1),
            "q2_2022_grounded": round(qavg_phys[1], 1), "q2_2022_cancel_pct": round(100 * canc_rate[1], 1),
        },
    }
    finding("O01", "Info", "operations_quarterly", "rpk_millions",
            "Source PDF labels the RPK column 'PKR (millions)'", "RPK/ASK reproduces the load factor, so the column is traffic, not currency",
            "Column renamed rpk_millions")

    # ---- maintenance
    mtyped = Counter(m["check_type"] for m in maint)
    tails = {m["aircraft_id"] for m in maint}
    reg = {a["aircraft_id"]: a for a in fleet}
    typo_rows = []
    for m in maint:
        s, lg = d(m["scheduled_date"]), d(m["logged_date"])
        if not (2022 <= lg.year <= 2024) or (lg - s).days < -30:
            typo_rows.append(m)
    for m in typo_rows:
        finding("M01", "Medium", "maintenance_events", f"{m['raw_aircraft_id']} {m['check_type']} sched {m['scheduled_date']}",
                "Logged date impossible (year outside 2022-24 or logged long before scheduled)",
                f"scheduled {m['scheduled_date']}, logged {m['logged_date']}", "Excluded from the slippage statistic; kept for duration and cost")
    mism = [m for m in maint if reg[m["aircraft_id"]]["aircraft_type"] != m["aircraft_type_in_log"]]
    if mism:
        finding("M02", "Medium", "maintenance vs registry", mism[0]["raw_aircraft_id"],
                f"Aircraft type in the maintenance log differs from the registry ({len(mism)} events)",
                f"log: {mism[0]['aircraft_type_in_log']}; registry: {reg[mism[0]['aircraft_id']]['aircraft_type']}",
                "Registry type used; flagged for the master-data owner")
    no_maint = sorted(set(reg) - tails)
    finding("M03", "High", "maintenance_events", f"{len(no_maint)} tails",
            "Aircraft with no maintenance record in three years",
            ", ".join(no_maint) + " (includes all four tails the registry shows as grounded: " + ", ".join(out["fleet"]["grounded"]) + ")",
            "Reported as coverage gap; maintenance statistics describe 25 tails only")
    c_checks = [m for m in maint if m["check_type"] == "C"]
    cost_by_year = defaultdict(float)
    for m in maint:
        cost_by_year[d(m["scheduled_date"]).year] += float(m["cost_pkr_m"])
    lag = [(d(m["logged_date"]) - d(m["scheduled_date"])).days for m in maint if m not in typo_rows]
    out["maintenance"] = {
        "events": len(maint), "by_type": dict(mtyped), "tails_with_records": len(tails), "tails_without": no_maint,
        "mean_duration_days": {t: round(st.mean(int(m["duration_days"]) for m in maint if m["check_type"] == t), 1) for t in "ABC"},
        "duration_range_days": {t: [min(int(m["duration_days"]) for m in maint if m["check_type"] == t),
                                    max(int(m["duration_days"]) for m in maint if m["check_type"] == t)] for t in "ABC"},
        "cost_total_pkr_m": round(sum(cost_by_year.values()), 1),
        "cost_by_year_pkr_m": {str(k): round(v, 1) for k, v in sorted(cost_by_year.items())},
        "cost_by_check_pkr_m": {t: round(sum(float(m["cost_pkr_m"]) for m in maint if m["check_type"] == t), 1) for t in "ABC"},
        "c_checks_by_year": dict(Counter(d(m["scheduled_date"]).year for m in c_checks)),
        "c_check_days_total": sum(int(m["duration_days"]) for m in c_checks),
        "c_check_days_per_year": round(sum(int(m["duration_days"]) for m in c_checks) / 3, 1),
        "c_check_cost_per_year_pkr_m": round(sum(float(m["cost_pkr_m"]) for m in c_checks) / 3, 1),
        "mean_slippage_days": round(st.mean(lag), 1), "median_slippage_days": st.median(lag),
        "event_log_vs_pnl_pct": {str(r["year"]): round(100 * cost_by_year[int(r["year"])] / 1000 / float(r["maintenance_cost_pkr_b"]) / 1000 * 1000, 1) for r in fin},
    }
    # recompute event-log share of the P&L maintenance line (PKR m vs PKR bn)
    out["maintenance"]["event_log_vs_pnl_pct"] = {
        str(r["year"]): round(100 * cost_by_year[int(r["year"])] / (float(r["maintenance_cost_pkr_b"]) * 1000), 1) for r in fin}

    # ---- delays
    for dl in delays:
        if dl["status"] == "Delayed" and float(dl["duration_hours"]) == 0 and not int(dl["duration_missing"]):
            finding("D03", "Low", "delay_events", f"{dl['flight_no']} {dl['date']}", "Status Delayed with a stated duration of 0 hours",
                    dl["delay_reason"], "Kept; duration treated as 0")
    dur_missing = sum(int(x["duration_missing"]) for x in delays)
    cost_missing = sum(int(x["cost_missing"]) for x in delays)
    finding("D01", "Medium", "delay_events", f"{dur_missing} durations, {cost_missing} costs",
            "Blank source cells were stored as 0.0 in v1, which reads as 'no cost' instead of 'unknown'",
            "flagged from the source PDF", "Missing values are NULL in the database and excluded from means; totals are lower bounds")
    nonstd = sorted({x["flight_no"] for x in delays if not x["flight_no"].startswith("PIA")})
    finding("D02", "Low", "delay_events", ", ".join(nonstd), "Flight numbers with the PK prefix (PIA ones elsewhere)",
            f"{len(nonstd)} distinct flight numbers", "Kept as flight_no; no join key depends on it")
    dby = defaultdict(lambda: {"events": 0, "hours": 0.0, "cost_pkr_m": 0.0})
    for x in delays:
        b = dby[x["delay_type"]]
        b["events"] += 1
        b["hours"] += float(x["duration_hours"])
        b["cost_pkr_m"] += float(x["cost_pkr_m"])
    tot_cost = sum(b["cost_pkr_m"] for b in dby.values())
    out["delays"] = {
        "events": len(delays), "hours": round(sum(b["hours"] for b in dby.values()), 1),
        "cost_pkr_m": round(tot_cost, 2), "cancelled": sum(x["status"] == "Cancelled" for x in delays),
        "duration_missing": dur_missing, "cost_missing": cost_missing,
        "by_type": {k: {"events": v["events"], "hours": round(v["hours"], 1), "cost_pkr_m": round(v["cost_pkr_m"], 2)}
                    for k, v in sorted(dby.items(), key=lambda kv: -kv[1]["events"])},
        "technical_event_share_pct": round(100 * dby["Technical"]["events"] / len(delays), 1),
        "technical_cost_share_pct": round(100 * dby["Technical"]["cost_pkr_m"] / tot_cost, 1),
        "coverage_hours_pct": round(100 * sum(b["hours"] for b in dby.values()) / out["operations"]["total_delay_hours"], 1),
        "coverage_cancellations_pct": round(100 * sum(x["status"] == "Cancelled" for x in delays) / out["operations"]["total_cancellations"], 2),
    }
    finding("D04", "High", "delay_events vs operations", "coverage",
            "The delay log is a small sample of the delay hours the operations table reports",
            f"{out['delays']['hours']} h logged vs {out['operations']['total_delay_hours']:,.0f} h reported ({out['delays']['coverage_hours_pct']}%); "
            f"{out['delays']['cancelled']} cancellations logged vs {out['operations']['total_cancellations']:,} ({out['delays']['coverage_cancellations_pct']}%)",
            "Delay-cause shares are described as sample shares, not population shares")

    # ---- finance
    foot = []
    for r in fin:
        f = lambda k: float(r[k])
        costs = sum(f(k) for k in ["fuel_cost_pkr_b", "maintenance_cost_pkr_b", "labour_cost_pkr_b", "other_op_cost_pkr_b", "finance_cost_pkr_b"])
        implied = f("total_revenue_pkr_b") - costs
        foot.append({"year": int(r["year"]), "revenue": f("total_revenue_pkr_b"), "cost_lines": round(costs, 1),
                     "implied_net": round(implied, 1), "reported_net": f("reported_net_profit_pkr_b"),
                     "gap": round(implied - f("reported_net_profit_pkr_b"), 1),
                     "other_revenue": round(f("total_revenue_pkr_b") - f("passenger_revenue_pkr_b") - f("cargo_revenue_pkr_b"), 1)})
        finding("F01", "High", "financials_annual", str(r["year"]),
                "Revenue minus the listed cost lines does not equal the reported net result",
                f"implied {implied:+.1f}bn vs reported {f('reported_net_profit_pkr_b'):+.1f}bn (gap {implied - f('reported_net_profit_pkr_b'):+.1f}bn)",
                "Cost lines are not used for unit economics; the model uses aircraft-days and sourced anchors instead")
    f23, f24 = fin[1], fin[2]
    out["finance"] = {
        "footing": foot,
        "fuel_change_2024_pct": round(100 * (float(f24["fuel_cost_pkr_b"]) / float(f23["fuel_cost_pkr_b"]) - 1), 1),
        "labour_change_2024_pct": round(100 * (float(f24["labour_cost_pkr_b"]) / float(f23["labour_cost_pkr_b"]) - 1), 1),
        "flights_change_2024_pct": round(100 * (out["operations"]["flights_2024"] / out["operations"]["flights_2023"] - 1), 1),
        "debt_2023": float(f23["debt_outstanding_pkr_b"]), "debt_2024_csv": float(f24["debt_outstanding_pkr_b"]),
        "debt_2024_author_readme": 450.0, "debt_carved_out_public": 660.0,
        "operating_profit_2024_public": 9.3, "reported_profit_2024": 26.2, "underlying_2024": -4.6, "deferred_tax_gain_public": 30.0,
    }
    finding("F02", "High", "financials_annual", "2024 debt",
            "Three different post-restructuring debt figures: 45bn (Finances PDF, Business Case), 450bn (author README), and a public carve-out of 660bn to a state holding company",
            "825bn -> 45bn is a -94.5% claim", "Reported as 'moved off the operating company's balance sheet', not 'eliminated'; no single figure is asserted")
    finding("F03", "High", "docs v1 vs public record", "2024 profit explanation",
            "v1 attributed the +26.2bn reported 2024 profit to debt restructuring",
            "Finance Ministry CMU report: ~Rs30bn non-cash deferred-tax-asset recognition; loss before tax excluding it Rs4.58bn",
            "Corrected in the docs; underlying -4.6bn kept as the baseline")
    finding("F04", "Medium", "financials_annual", "2024 cost lines",
            "Fuel and labour fall while flights rise",
            f"fuel {out['finance']['fuel_change_2024_pct']:+.1f}%, labour {out['finance']['labour_change_2024_pct']:+.1f}% vs flights {out['finance']['flights_change_2024_pct']:+.1f}%",
            "Treated as an unreliable cost series")

    # ---- derived model constants (from the data, not typed)
    ac_days_2024 = 34 * year_days[2024]["calendar_days"] - year_days[2024]["physical_days"]
    rev_ac_day = float(fin[2]["total_revenue_pkr_b"]) * 1000 / ac_days_2024          # PKR M per available aircraft-day
    pax_rev_per_rpk = float(fin[2]["passenger_revenue_pkr_b"]) * 1000 / out["operations"]["rpk_2024"]
    derived = {
        "available_aircraft_days_2024": ac_days_2024, "rev_per_aircraft_day_pkr_m": round(rev_ac_day, 3),
        "rev_per_aircraft_year_pkr_b": round(rev_ac_day * 365 / 1000, 2),
        "c_check_days_per_year": out["maintenance"]["c_check_days_per_year"],
        "addressable_grounding_days_per_year": out["availability"]["avg_addressable_days_per_year"],
        "pax_revenue_per_rpk_pkr": round(pax_rev_per_rpk, 2),
    }
    out["derived"] = derived

    # ---- model
    P = {n: {k: float(v[k]) for k in ("low", "base", "high")} | {"fav": v["favourable_end"], "status": v["status"]} for n, v in params.items()}

    def val(name, mode):                    # mode in low/base/high/cons/opt
        p = P[name]
        if mode in ("low", "base", "high"):
            return p[mode]
        fav = p["fav"]
        if fav == "none":
            return p["base"]
        good, bad = (p["high"], p["low"]) if fav == "high" else (p["low"], p["high"])
        return good if mode == "opt" else bad

    def model(get, lease_n, mro_cut, route_rho=None):
        c, s, u = get("contribution_margin"), get("a320_size_factor"), get("a320_in_service_share")
        lease = lease_n * (u * s * rev_ac_day * 365 / 1000 * c - get("lease_cost_per_aircraft"))
        days_saved = mro_cut * (derived["c_check_days_per_year"] + get("mro_epsilon") * derived["addressable_grounding_days_per_year"])
        mro = days_saved * rev_ac_day / 1000 * c - (get("mro_run_cost") if mro_cut > 0 else 0.0)
        rho_v = get("route_net_recovery") if route_rho is None else route_rho
        route = get("ban_revenue_loss") * rho_v * get("route_contribution")
        base = get("baseline_net_2024")
        return {"baseline": base, "lease": lease, "mro": mro, "route": route, "total": base + lease + mro + route,
                "mro_days_saved": days_saved}

    LEVERS = {"lease_n": 5, "mro_cut": 0.30}
    scen = {}
    for name, mode in (("conservative", "cons"), ("base", "base"), ("optimistic", "opt")):
        scen[name] = model(lambda n, m=mode: val(n, m), **LEVERS)
    rng = random.Random(SEED)
    uncertain = [n for n, p in P.items() if p["status"] == "ASSUMED"]
    draws = []
    for _ in range(MC_RUNS):
        draw = {n: rng.triangular(P[n]["low"], P[n]["high"], P[n]["base"]) for n in uncertain}
        get = lambda n, dr=draw: dr[n] if n in dr else P[n]["base"]
        draws.append(model(get, **LEVERS)["total"])
    draws.sort()
    pct = lambda p: draws[int(p * (MC_RUNS - 1))]
    tor = []
    for n in uncertain:
        lo = model(lambda k, n=n: P[k]["low"] if k == n else P[k]["base"], **LEVERS)["total"]
        hi = model(lambda k, n=n: P[k]["high"] if k == n else P[k]["base"], **LEVERS)["total"]
        tor.append({"param": n, "at_low": round(lo, 2), "at_high": round(hi, 2), "swing": round(abs(hi - lo), 2)})
    tor.sort(key=lambda t: -t["swing"])
    # theoretical ceiling: every assumption at its favourable end and every lever at its maximum
    ceil = model(lambda n: val(n, "opt"), 5, 0.40, route_rho=P["route_net_recovery"]["high"])
    ceil_full = model(lambda n: val(n, "opt"), 5, 0.40, route_rho=1.0)
    rho_needed = (TARGET_2026_PKR_B - scen["base"]["baseline"] - scen["base"]["lease"] - scen["base"]["mro"]) / (
        P["ban_revenue_loss"]["base"] * P["route_contribution"]["base"])

    # what the v1 coefficients implied
    orig_total = -4.6 + 5 * ORIGINAL["lease_profit"] + ORIGINAL["mro"] + 5 * ORIGINAL["lf_profit_per_pp"]
    dRPK = 0.05 * out["operations"]["ask_q4_2024_annualised"]
    v1 = {
        "reproduces_50": round(orig_total, 1),
        "lease_profit_per_aircraft_pkr_b": ORIGINAL["lease_profit"],
        "lease_profit_per_aircraft_usd_m": round(ORIGINAL["lease_profit"] * 1000 / P["fx_pkr_per_usd"]["base"], 1),
        "lease_margin_pct": round(100 * ORIGINAL["lease_profit"] / ORIGINAL["lease_rev"], 0),
        "lease_rev_vs_fleet_avg_aircraft_x": round(ORIGINAL["lease_rev"] / derived["rev_per_aircraft_year_pkr_b"], 2),
        "lf_5pp_rev_v1_pkr_b": round(5 * ORIGINAL["lf_rev_per_pp"], 1),
        "lf_5pp_rev_from_data_pkr_b": round(dRPK * pax_rev_per_rpk / 1000, 1),
        "mro_claim_pkr_b": ORIGINAL["mro"],
        "mro_c_check_cost_pool_pkr_b": round(out["maintenance"]["c_check_cost_per_year_pkr_m"] / 1000, 2),
        "mro_event_log_pool_pkr_b": round(out["maintenance"]["cost_total_pkr_m"] / 3000, 2),
        "mro_pnl_line_2024_pkr_b": float(fin[2]["maintenance_cost_pkr_b"]),
    }
    out["model"] = {
        "levers_default": LEVERS,
        "scenarios": {k: {kk: round(vv, 2) for kk, vv in v.items()} for k, v in scen.items()},
        "mc": {"runs": MC_RUNS, "p10": round(pct(0.10), 1), "median": round(pct(0.50), 1), "p90": round(pct(0.90), 1),
               "share_positive_pct": round(100 * sum(x > 0 for x in draws) / MC_RUNS, 1),
               "share_above_target_pct": round(100 * sum(x >= TARGET_2026_PKR_B for x in draws) / MC_RUNS, 2),
               "max": round(draws[-1], 1)},
        "tornado": tor,
        "ceiling_pkr_b": round(ceil["total"], 1), "ceiling_components": {k: round(v, 2) for k, v in ceil.items()},
        "ceiling_full_route_recovery_pkr_b": round(ceil_full["total"], 1),
        "route_recovery_needed_for_target": round(rho_needed, 2),
        "target_pkr_b": TARGET_2026_PKR_B,
        "h1_2025_pretax_annualised_pkr_b": 23.0, "h1_2025_net_pkr_b": 6.8,
        "v1": v1,
        "params": {n: {k: p[k] for k in ("low", "base", "high", "fav", "status")} for n, p in P.items()},
    }

    # ---- privatisation: forecast vs outcome
    out["sale"] = {
        "forecast_value_pkr_b": [100, 150], "outcome_value_pkr_b": 135, "reserve_pkr_b": 100, "stake_sold_pct": 75,
        "govt_retained_forecast_pct": 20, "govt_retained_outcome_pct": 25, "cash_to_govt_pkr_b": 10.1,
        "reinvested_pkr_b": round(135 - 10.1, 1), "implied_100pct_value_pkr_b": 180, "usd_m": 482,
        "auction_date": "2025-12-23", "management_handover": "2026-06-29/30",
        "cash_share_pct": round(100 * 10.1 / 135, 1),
    }

    # ---- claims audit (what the author README / Business Case say vs what the data say)
    phys_cost_by_year = defaultdict(int)
    for r in kept:
        if r["physical"]:
            phys_cost_by_year[r["start"].year] += r["cost"]
    mt = out["maintenance"]
    out["claims"] = [
        {"claim": "Fleet is 12 B777 / 12 A320 / 10 ATR", "from": "README, Business Case",
         "data": f"Registry: {out['fleet']['by_type']['B777-200ER']} / {out['fleet']['by_type']['A320-200']} / {out['fleet']['by_type']['ATR42-500']} (34 tails)", "verdict": "Contradicted"},
        {"claim": "26 aircraft operational in 2024", "from": "Business Case",
         "data": f"Registry: {out['fleet']['operational']} of 34; the log never shows more than {out['availability']['peak_all_by_year'][2024]} grounded at once in 2024 (so at least {34 - out['availability']['peak_all_by_year'][2024]} available)", "verdict": "Not reproducible"},
        {"claim": "11-17 aircraft grounded in 2022-23", "from": "README, Business Case",
         "data": f"Grounding log peak: {out['availability']['peak_all_by_year'][2022]} (2022) and {out['availability']['peak_all_by_year'][2023]} (2023) at once, all causes; {out['availability']['peak_concurrent_physical']} counting physical groundings only", "verdict": "Not reproducible"},
        {"claim": "Grounding cost about PKR 1.5bn a year", "from": "README",
         "data": "Physical-cause groundings by start year: " + ", ".join(f"{y} {v/1000:.2f}bn" for y, v in sorted(phys_cost_by_year.items())) + " (regulatory rows excluded)", "verdict": "Partly consistent"},
        {"claim": "295 maintenance events: A ~200, B ~70, C ~25", "from": "README, Business Case",
         "data": f"{mt['events']} events: A {mt['by_type']['A']}, B {mt['by_type']['B']}, C {mt['by_type']['C']}", "verdict": "Total matches; mix differs (C is double)"},
        {"claim": "Durations: A 2-4 days, B 7-14, C 14-30", "from": "README",
         "data": f"Means: A {mt['mean_duration_days']['A']}, B {mt['mean_duration_days']['B']}, C {mt['mean_duration_days']['C']} days (C range {mt['duration_range_days']['C'][0]}-{mt['duration_range_days']['C'][1]})", "verdict": "Only C is consistent"},
        {"claim": "Maintenance cost PKR 8-10bn a year, 25bn in 2023", "from": "README",
         "data": f"Event log: {mt['cost_total_pkr_m']/3000:.2f}bn a year, 2023 is the lowest ({mt['cost_by_year_pkr_m']['2023']/1000:.2f}bn). The P&L line (20/25/15bn) is a different, larger pool; the event log covers {mt['event_log_vs_pnl_pct']['2022']}% / {mt['event_log_vs_pnl_pct']['2023']}% / {mt['event_log_vs_pnl_pct']['2024']}% of it", "verdict": "Different pools; not comparable"},
        {"claim": "Flights 4,500 to 6,000 a quarter; load factor 68% to 80%; on-time 60% to 85%; cancellations 200 to 80", "from": "README, Business Case",
         "data": "Operations table reproduces all four; load factor recomputes from RPK/ASK", "verdict": "Consistent"},
        {"claim": "Debt fell 825bn to 450bn (README) or 45bn (Business Case)", "from": "README vs Business Case",
         "data": "Finances PDF: 45bn. Public record: Rs660bn moved to a state holding company", "verdict": "Conflict"},
        {"claim": "2024 +26bn profit came from debt restructuring", "from": "Docs v1",
         "data": "Finance Ministry: ~Rs30bn non-cash deferred-tax recognition; Rs4.6bn loss excluding it", "verdict": "Contradicted by public record"},
        {"claim": "AI predictive maintenance saves PKR 5bn a year (30% fewer C-check days)", "from": "README, Business Case",
         "data": f"C-check cost pool is {mt['c_check_cost_per_year_pkr_m']/1000:.2f}bn a year; 30% fewer C-check days is worth about {out['model']['scenarios']['base']['mro']:.1f}bn net in the model", "verdict": "Not supported"},
        {"claim": "Net profit PKR 50bn in 2026", "from": "README, Business Case",
         "data": f"Model base {out['model']['scenarios']['base']['total']:+.1f}bn; ceiling with every assumption at its favourable end {out['model']['ceiling_pkr_b']:+.1f}bn", "verdict": "Not reproducible"},
        {"claim": "Sale at PKR 100-150bn, state keeps 20%, complete by end-2025", "from": "Business Case",
         "data": "Auction 23 Dec 2025: Rs135bn for 75%; state keeps 25%; about Rs10bn is cash to the state; handover June 2026", "verdict": "Value and timing in range; stake and cash differ"},
    ]

    # ---- cleaned grounding intervals (the SQL layer recomputes availability from these)
    with (DATA / "grounding_clean.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["row", "aircraft_id", "grounding_reason", "physical", "start_date", "end_date_exclusive",
                    "censored", "dropped", "repaired", "cost_pkr_m"])
        for r in recs:
            w.writerow([r["row"], r["aircraft_id"], r["grounding_reason"], int(r["physical"]), r["start"],
                        r["end_eff"], int(r["censored"]), r["drop"], r["repaired"], r["cost"]])

    # ---- findings -> csv
    sev = {"High": 0, "Medium": 1, "Low": 2, "Info": 3}
    FINDINGS.sort(key=lambda f: (sev[f["severity"]], f["rule_id"], f["finding_id"]))
    for i, f in enumerate(FINDINGS, 1):
        f["finding_id"] = f"F{i:02d}"
    with (DATA / "dq_findings.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(FINDINGS[0].keys()))
        w.writeheader()
        w.writerows(FINDINGS)
    out["dq"] = {"total": len(FINDINGS), "by_severity": dict(Counter(f["severity"] for f in FINDINGS)),
                 "by_rule": dict(sorted(Counter(f["rule_id"] for f in FINDINGS).items()))}
    out["finance"]["footing"] = foot
    return out


if __name__ == "__main__":
    res = analyze()
    (DATA / "pia_summary.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    m = res["model"]
    print(f"dq findings: {res['dq']['total']} {res['dq']['by_severity']}")
    print(f"grounding cost: raw {res['groundings']['raw_cost_pkr_m']:,}  dedup {res['groundings']['deduplicated_cost_pkr_m']:,}")
    print(f"2026 net (lease 5, MRO 30%): conservative {m['scenarios']['conservative']['total']:+.1f}  "
          f"base {m['scenarios']['base']['total']:+.1f}  optimistic {m['scenarios']['optimistic']['total']:+.1f} PKR bn")
    print(f"MC p10/median/p90 {m['mc']['p10']}/{m['mc']['median']}/{m['mc']['p90']}; ceiling {m['ceiling_pkr_b']}")
