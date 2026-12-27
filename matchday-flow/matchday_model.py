#!/usr/bin/env python3
"""
Matchday Flow - Allianz Arena (FC Bayern Munchen) Bundesliga 2026/27: seats, gates and half-time kiosks.

Three coupled, DETERMINISTIC fluid-flow models driven by one parameter register (data/parameters.csv):

  1. SEATS     no-shows -> official Zweitmarkt listing -> resale        (closed form)
  2. GATES     arrival profile -> entry queue at balance-adjusted capacity (per-minute fluid queue)
  3. HALFTIME  kiosk arrivals in a 15-minute break -> walk-up queue with balking / mobile pick-up lane

Every parameter is tagged SOURCED (real, cited) or ASSUMED (low/base/high range).  The model reports scenario results,
one-at-a-time sensitivity, Monte Carlo, break-even curves and a stochastic cross-check.  Standard library only.

Run:  python3 matchday_model.py
"""
import csv
import heapq
import json
import math
import random
from datetime import date
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
OUT_JSON = DATA / "summary.json"
OUT_RESULTS = DATA / "match_results.csv"

LEVER_KEYS = ["list_rate_tobe", "balance_eff_tobe", "nudge_share_tobe", "mobile_adoption_tobe", "mobile_basket_uplift"]
STEPS_PER_MIN = 10          # half-time time grid: 0.1 min


# ------------------------------------------------------------------ loading
def load_register(path=DATA / "parameters.csv"):
    reg = {}
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            reg[r["key"]] = {"group": r["group"], "label": r["label"], "unit": r["unit"], "base": float(r["base"]),
                             "low": float(r["low"]), "high": float(r["high"]), "status": r["status"],
                             "source": r["source_or_rationale"]}
    return reg


def base_params(reg):
    return {k: v["base"] for k, v in reg.items()}


def load_fixtures(path=DATA / "fixtures_2026_27.csv"):
    out = []
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            d = date.fromisoformat(r["date_start"])
            out.append({"id": r["match_id"], "matchday": int(r["matchday"]), "date": r["date_start"], "date_end": r["date_end"],
                        "weekday": d.strftime("%a"), "opponent": r["opponent"], "day_type": r["day_type"],
                        "kickoff": r["kickoff"] or "TBD", "tier": r["demand_tier"],
                        "requests": int(r["club_statement_requests"]) if r["club_statement_requests"] else None})
    return out


# ------------------------------------------------------------------ small maths (same formulas in the JS port)
def erf(x):
    s = -1.0 if x < 0 else 1.0
    x = abs(x)
    t = 1.0 / (1.0 + 0.3275911 * x)
    y = 1.0 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * math.exp(-x * x)
    return s * y


def lognorm_cdf(w, median, sigma):
    if w <= 0:
        return 0.0
    return 0.5 * (1.0 + erf((math.log(w) - math.log(median)) / (sigma * math.sqrt(2.0))))


# ------------------------------------------------------------------ 1. seats
def noshow_multiplier(p, fx):
    m = {"midweek": p["mult_midweek"], "fri_night": p["mult_fri_night"], "sat_evening": p["mult_sat_evening"],
         "weekend": p["mult_weekend"]}[fx["day_type"]]
    return m * (p["mult_highest"] if fx["tier"] == "highest" else 1.0)


def seat_model(p, fx, list_rate):
    cap = p["capacity"]
    no_shows = cap * p["noshow_base"] * noshow_multiplier(p, fx)
    resold = no_shows * list_rate * p["resale_prob"]
    net_per_resale = p["avg_ticket_eur"] * (p["fee_adv_pct"] + 1.0 - p["season_credit_ratio"])
    return {"no_shows": no_shows, "listed": no_shows * list_rate, "resold": resold, "empty": no_shows - resold,
            "attendance": cap - (no_shows - resold), "fee_revenue": resold * p["avg_ticket_eur"] * p["fee_adv_pct"],
            "club_net_resale": resold * net_per_resale}


# ------------------------------------------------------------------ 2. gates
def gate_model(p, attendance, eta, nudge_share, want_series=False):
    W = int(round(p["arrival_window_min"]))
    pre = W + 40                       # timeline starts 40 min before the arrival window so shifts never clamp
    K = pre + 60                       # 60 min after kick-off to drain
    a, b = p["arrival_beta_a"], p["arrival_beta_b"]
    base = [0.0] * K
    for k in range(K):
        tau = pre - (k + 0.5)          # minutes before kick-off at the middle of bin k
        if 0 < tau < W:
            x = 1.0 - tau / W
            base[k] = (x ** (a - 1.0)) * ((1.0 - x) ** (b - 1.0))
    tot = sum(base)
    base = [v / tot for v in base]
    shift = int(round(p["nudge_shift_min"]))
    mass = [(1.0 - nudge_share) * base[k] + nudge_share * (base[k + shift] if k + shift < K else 0.0) for k in range(K)]
    cap_min = p["gates_n"] * p["gate_rate_per_h"] / 60.0 * eta
    q = 0.0
    wsum = 0.0
    late = 0.0
    peak_q = 0.0
    pairs = []
    series = []
    for k in range(K):
        arr = attendance * mass[k]
        w = (q + arr / 2.0) / cap_min
        tau = pre - (k + 0.5)
        if arr > 0:
            wsum += arr * w
            pairs.append((w, arr))
            if w > tau:
                late += arr
        q = max(0.0, q + arr - cap_min)
        peak_q = max(peak_q, q)
        if want_series:
            series.append({"t": -tau, "arrivals": arr, "queue": q, "wait": w})
    pairs.sort()
    acc, p90 = 0.0, 0.0
    for w, arr in pairs:
        acc += arr
        if acc >= 0.9 * attendance:
            p90 = w
            break
    out = {"mean_wait_min": wsum / attendance, "p90_wait_min": p90, "late_fans": late, "late_share": late / attendance,
           "peak_queue": peak_q, "capacity_per_min": cap_min, "fan_minutes": wsum}
    if want_series:
        out["series"] = series
    return out


# ------------------------------------------------------------------ 3. half-time (per 1000 attending fans)
def _queue_stage(p, inflow_total, weights, mu, service_min, T, dt):
    """Fluid queue with balking.  Returns sold, joined, wait_sum, lost customers, queue series."""
    Q = sold = joined = wait_sum = 0.0
    series = []
    deadline = T - p["walk_back_min"]
    for i, wt in enumerate(weights):
        t = (i + 0.5) * dt
        arr = inflow_total * wt
        wait = Q / mu if mu > 0 else 1e9
        bal = 1.0 if (t + wait + service_min > deadline) else lognorm_cdf(wait, p["patience_median_min"], p["patience_sigma"])
        join = arr * (1.0 - bal)
        Q += join
        s = min(Q, mu * dt)
        Q -= s
        sold += s
        joined += join
        wait_sum += join * wait
        series.append((t, Q, wait))
    return {"sold": sold, "joined": joined, "wait_sum": wait_sum, "series": series}


def halftime_model(p, adoption, basket_uplift, want_series=False):
    T = p["halftime_min"]
    dt = 1.0 / STEPS_PER_MIN
    n = int(round(T * STEPS_PER_MIN))
    t0, deadline = 0.5, T - p["walk_back_min"]
    raw = []
    for i in range(n):
        t = (i + 0.5) * dt
        raw.append(math.exp(-(t - t0) / p["arrival_tau_min"]) if t0 <= t <= deadline else 0.0)
    s_raw = sum(raw)
    weights = [v / s_raw for v in raw]
    buyers = 1000.0 * p["p_buy"]
    walk = _queue_stage(p, buyers * (1.0 - adoption), weights, 1.0 / (p["service_walk_s"] / 60.0) * p["pos_per_1000"],
                        p["service_walk_s"] / 60.0, T, dt)
    pick = _queue_stage(p, buyers * adoption, weights, 1.0 / (p["service_pickup_s"] / 60.0) * p["pickup_per_1000"],
                        p["service_pickup_s"] / 60.0, T, dt)
    sold = walk["sold"] + pick["sold"]
    joined = walk["joined"] + pick["joined"]
    out = {"buyers": buyers, "sold_walk": walk["sold"], "sold_pick": pick["sold"], "lost_share": 1.0 - sold / buyers,
           "mean_wait_walk_min": walk["wait_sum"] / walk["joined"] if walk["joined"] > 0 else 0.0,
           "mean_wait_all_min": (walk["wait_sum"] + pick["wait_sum"]) / joined if joined > 0 else 0.0,
           "wait_minutes_per_1000": walk["wait_sum"] + pick["wait_sum"],
           "gross_per_1000": walk["sold"] * p["basket_eur"] + pick["sold"] * p["basket_eur"] * (1.0 + basket_uplift)}
    if want_series:
        out["series_walk"] = walk["series"]
        out["series_pick"] = pick["series"]
    return out


# ------------------------------------------------------------------ scenarios & season
def levers_asis(p):
    return {"list_rate": p["list_rate_asis"], "eta": p["balance_eff_asis"], "nudge": 0.0, "adoption": 0.0, "uplift": 0.0}


def levers_tobe(p, which=None):
    full = {"list_rate": p["list_rate_tobe"], "eta": p["balance_eff_tobe"], "nudge": p["nudge_share_tobe"],
            "adoption": p["mobile_adoption_tobe"], "uplift": p["mobile_basket_uplift"]}
    if which is None:
        return full
    out = levers_asis(p)
    for k in which:
        out[k] = full[k]
    return out


def run_match(p, fx, lv, want_series=False):
    s = seat_model(p, fx, lv["list_rate"])
    g = gate_model(p, s["attendance"], lv["eta"], lv["nudge"], want_series)
    h = halftime_model(p, lv["adoption"], lv["uplift"], want_series)
    gross = h["gross_per_1000"] * s["attendance"] / 1000.0
    r = {"match_id": fx["id"], "no_shows": s["no_shows"], "resold": s["resold"], "empty": s["empty"], "attendance": s["attendance"],
         "fee_revenue": s["fee_revenue"], "club_net_resale": s["club_net_resale"],
         "gate_mean_wait": g["mean_wait_min"], "gate_p90_wait": g["p90_wait_min"], "late_fans": g["late_fans"],
         "gate_fan_hours": g["fan_minutes"] / 60.0,
         "ht_lost_share": h["lost_share"], "ht_wait_walk": h["mean_wait_walk_min"], "ht_wait_all": h["mean_wait_all_min"],
         "ht_fan_hours": h["wait_minutes_per_1000"] * s["attendance"] / 1000.0 / 60.0,
         "gross_concessions": gross, "club_net_concessions": gross * p["club_net_share_conc"]}
    if want_series:
        r["gate_series"], r["ht_series_walk"], r["ht_series_pick"] = g["series"], h["series_walk"], h["series_pick"]
    return r


def run_season(p, fixtures, lv):
    rows = [run_match(p, fx, lv) for fx in fixtures]
    n = len(rows)
    att = sum(r["attendance"] for r in rows)
    S = lambda k: sum(r[k] for r in rows)
    return {
        "rows": rows, "matches": n,
        "avg_empty_per_match": S("empty") / n, "avg_attendance": att / n, "resold_total": S("resold"),
        "fee_revenue": S("fee_revenue"), "club_net_resale": S("club_net_resale"),
        "gate_mean_wait": sum(r["gate_mean_wait"] * r["attendance"] for r in rows) / att,
        "gate_p90_wait": sum(r["gate_p90_wait"] * r["attendance"] for r in rows) / att,
        "late_fans": S("late_fans"), "late_share": S("late_fans") / att, "gate_fan_hours": S("gate_fan_hours"),
        "ht_lost_share": sum(r["ht_lost_share"] * r["attendance"] for r in rows) / att,
        "ht_wait_walk": sum(r["ht_wait_walk"] * r["attendance"] for r in rows) / att,
        "ht_fan_hours": S("ht_fan_hours"),
        "gross_concessions": S("gross_concessions"), "club_net_concessions": S("club_net_concessions"),
    }


def compare(p, fixtures, lv_to, lv_as=None):
    a = run_season(p, fixtures, lv_as or levers_asis(p))
    b = run_season(p, fixtures, lv_to)
    d = {
        "recovered_seats": b["resold_total"] - a["resold_total"],
        "empty_per_match": [a["avg_empty_per_match"], b["avg_empty_per_match"]],
        "fee_revenue_uplift": b["fee_revenue"] - a["fee_revenue"],
        "gross_concession_uplift": b["gross_concessions"] - a["gross_concessions"],
        "club_net_concession_uplift": b["club_net_concessions"] - a["club_net_concessions"],
        "gate_mean_wait": [a["gate_mean_wait"], b["gate_mean_wait"]],
        "gate_p90_wait": [a["gate_p90_wait"], b["gate_p90_wait"]],
        "late_share": [a["late_share"], b["late_share"]],
        "late_fans_avoided": a["late_fans"] - b["late_fans"],
        "ht_lost_share": [a["ht_lost_share"], b["ht_lost_share"]],
        "ht_wait_walk": [a["ht_wait_walk"], b["ht_wait_walk"]],
        "fan_hours_saved": (a["gate_fan_hours"] - b["gate_fan_hours"]) + (a["ht_fan_hours"] - b["ht_fan_hours"]),
    }
    d["club_value"] = d["fee_revenue_uplift"] + d["club_net_concession_uplift"]
    return d, a, b


# ------------------------------------------------------------------ analyses
def scenario_params(reg, which):
    """which in conservative|base|ambitious: lever params at low/base/high, everything else at base."""
    p = base_params(reg)
    if which == "conservative":
        for k in LEVER_KEYS:
            p[k] = reg[k]["low"]
    elif which == "ambitious":
        for k in LEVER_KEYS:
            p[k] = reg[k]["high"]
    return p


def lever_attribution(p, fixtures):
    groups = {"Seat listing (Zweitmarkt reminders)": ["list_rate"], "Gate guidance (balance)": ["eta"],
              "Early-arrival nudges": ["nudge"], "Mobile pre-order and pick-up": ["adoption", "uplift"]}
    out = {}
    for name, keys in groups.items():
        d, _, _ = compare(p, fixtures, levers_tobe(p, keys))
        out[name] = {"club_value": d["club_value"], "gross_concession_uplift": d["gross_concession_uplift"],
                     "recovered_seats": d["recovered_seats"], "fan_hours_saved": d["fan_hours_saved"],
                     "late_fans_avoided": d["late_fans_avoided"]}
    full, _, _ = compare(p, fixtures, levers_tobe(p))
    ssum = sum(v["club_value"] for v in out.values())
    out["_all"] = {"club_value": full["club_value"], "sum_of_levers": ssum, "interaction": full["club_value"] - ssum,
                   "fan_hours_saved": full["fan_hours_saved"], "recovered_seats": full["recovered_seats"],
                   "gross_concession_uplift": full["gross_concession_uplift"], "late_fans_avoided": full["late_fans_avoided"]}
    return out


def tornado(reg, fixtures):
    p0 = base_params(reg)
    base_v = compare(p0, fixtures, levers_tobe(p0))[0]["club_value"]
    rows = []
    for k, m in reg.items():
        if m["status"] != "ASSUMED" or m["low"] == m["high"]:
            continue
        vals = []
        for bound in ("low", "high"):
            p = dict(p0)
            p[k] = m[bound]
            vals.append(compare(p, fixtures, levers_tobe(p))[0]["club_value"])
        rows.append({"key": k, "label": m["label"], "low_value": vals[0], "high_value": vals[1], "swing": abs(vals[1] - vals[0]),
                     "low": m["low"], "high": m["high"]})
    rows.sort(key=lambda r: r["swing"], reverse=True)
    return {"base_club_value": base_v, "rows": rows}


def _ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    for rank, i in enumerate(order):
        r[i] = rank
    return r


def spearman(xs, ys):
    rx, ry = _ranks(xs), _ranks(ys)
    n = len(xs)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den else 0.0


def monte_carlo(reg, fixtures, runs=3000, seed=2027):
    rng = random.Random(seed)
    keys = [k for k, m in reg.items() if m["status"] == "ASSUMED" and m["low"] < m["high"]]
    draws = {k: [] for k in keys}
    metrics = {k: [] for k in ["club_value", "gross_concession_uplift", "fee_revenue_uplift", "recovered_seats", "fan_hours_saved",
                               "late_fans_avoided", "gate_wait_tobe", "ht_lost_tobe"]}
    for _ in range(runs):
        p = base_params(reg)
        for k in keys:
            m = reg[k]
            p[k] = rng.triangular(m["low"], m["high"], m["base"])
            draws[k].append(p[k])
        p["list_rate_tobe"] = max(p["list_rate_tobe"], p["list_rate_asis"])        # a lever cannot make things worse
        p["balance_eff_tobe"] = max(p["balance_eff_tobe"], p["balance_eff_asis"])
        d, _, _ = compare(p, fixtures, levers_tobe(p))
        metrics["club_value"].append(d["club_value"])
        metrics["gross_concession_uplift"].append(d["gross_concession_uplift"])
        metrics["fee_revenue_uplift"].append(d["fee_revenue_uplift"])
        metrics["recovered_seats"].append(d["recovered_seats"])
        metrics["fan_hours_saved"].append(d["fan_hours_saved"])
        metrics["late_fans_avoided"].append(d["late_fans_avoided"])
        metrics["gate_wait_tobe"].append(d["gate_mean_wait"][1])
        metrics["ht_lost_tobe"].append(d["ht_lost_share"][1])

    def q(xs, f):
        s = sorted(xs)
        return s[min(len(s) - 1, int(f * len(s)))]

    stats = {k: {"mean": sum(v) / runs, "p10": q(v, .10), "p50": q(v, .50), "p90": q(v, .90)} for k, v in metrics.items()}
    drivers = sorted(({"key": k, "label": reg[k]["label"], "rho": spearman(draws[k], metrics["club_value"])} for k in keys),
                     key=lambda r: abs(r["rho"]), reverse=True)
    hist_lo, hist_hi = min(metrics["club_value"]), max(metrics["club_value"])
    bins = 24
    width = (hist_hi - hist_lo) / bins or 1.0
    counts = [0] * bins
    for v in metrics["club_value"]:
        counts[min(bins - 1, int((v - hist_lo) / width))] += 1
    return {"runs": runs, "seed": seed, "stats": stats, "prob_value_positive": sum(1 for v in metrics["club_value"] if v > 0) / runs,
            "drivers": drivers[:10], "hist": {"lo": hist_lo, "width": width, "counts": counts}}


def curves(p, fixtures):
    """Break-even style curves, computed on the base parameters for a typical weekend fixture and on the full season."""
    typical = next(f for f in fixtures if f["day_type"] == "weekend" and f["tier"] == "high")
    out = {"typical_fixture": typical["id"]}
    out["adoption"] = []
    for i in range(0, 21):
        a = i / 20.0
        h = halftime_model(p, a, p["mobile_basket_uplift"])
        out["adoption"].append({"adoption": a, "lost_share": h["lost_share"], "wait_walk": h["mean_wait_walk_min"],
                                "gross_per_1000": h["gross_per_1000"]})
    out["listing"] = []
    for i in range(0, 21):
        L = i / 20.0
        s = seat_model(p, typical, L)
        out["listing"].append({"list_rate": L, "empty": s["empty"], "resold": s["resold"], "fee_revenue": s["fee_revenue"]})
    out["gate_grid"] = {"eta": [round(0.6 + 0.05 * i, 2) for i in range(9)], "nudge": [round(0.05 * i, 2) for i in range(11)], "mean_wait": []}
    att = p["capacity"] * (1 - p["noshow_base"])
    for eta in out["gate_grid"]["eta"]:
        out["gate_grid"]["mean_wait"].append([gate_model(p, att, eta, n)["mean_wait_min"] for n in out["gate_grid"]["nudge"]])
    # equivalence: walk-up positions per 1000 needed (no mobile) to match the lost-share of the base mobile scenario
    target = halftime_model(p, p["mobile_adoption_tobe"], p["mobile_basket_uplift"])["lost_share"]
    lo, hi = p["pos_per_1000"], p["pos_per_1000"] * 6
    for _ in range(60):
        mid = (lo + hi) / 2
        q = dict(p)
        q["pos_per_1000"] = mid
        if halftime_model(q, 0.0, 0.0)["lost_share"] > target:
            lo = mid
        else:
            hi = mid
    out["equivalence"] = {"target_lost_share": target, "walkup_positions_needed": hi, "walkup_positions_today": p["pos_per_1000"],
                          "extra_positions_per_1000": hi - p["pos_per_1000"],
                          "extra_positions_whole_stadium": (hi - p["pos_per_1000"]) * p["capacity"] / 1000.0}
    # adoption needed for lost share <= 10% (if reachable)
    need = next((c["adoption"] for c in out["adoption"] if c["lost_share"] <= 0.10), None)
    out["adoption_for_lost_share_10pct"] = need
    return out


# ------------------------------------------------------------------ stochastic cross-check of the half-time fluid model
def des_halftime(p, reps=400, seed=7):
    """Event-based simulation of ONE 1000-fan sector's walk-up kiosks (FIFO, exponential service, individual lognormal patience)."""
    rng = random.Random(seed)
    T, wb = p["halftime_min"], p["walk_back_min"]
    t0, tau = 0.5, p["arrival_tau_min"]
    span = (T - wb) - t0
    servers = max(1, int(round(p["pos_per_1000"])))
    mean_s = p["service_walk_s"] / 60.0
    B = int(round(1000 * p["p_buy"]))
    lost_acc = wait_acc = join_acc = 0.0
    for _ in range(reps):
        arrivals = sorted(t0 - tau * math.log(1 - rng.random() * (1 - math.exp(-span / tau))) for _ in range(B))
        free = [0.0] * servers
        heapq.heapify(free)
        sold = 0
        wsum = 0.0
        joined = 0
        for t in arrivals:
            f = free[0]
            vw = max(0.0, f - t)
            patience = math.exp(rng.gauss(math.log(p["patience_median_min"]), p["patience_sigma"]))
            if vw > patience or t + vw + mean_s > T - wb:
                continue
            svc = rng.expovariate(1.0 / mean_s)
            heapq.heapreplace(free, max(f, t) + svc)
            joined += 1
            wsum += vw
            if max(f, t) + svc <= T - wb + 1e-9:
                sold += 1
        lost_acc += 1 - sold / B
        wait_acc += wsum / joined if joined else 0
    fluid = halftime_model(dict(p, pos_per_1000=float(servers)), 0.0, 0.0)
    return {"reps": reps, "servers": servers, "des_lost_share": lost_acc / reps, "fluid_lost_share": fluid["lost_share"],
            "des_wait_min": wait_acc / reps, "fluid_wait_min": fluid["mean_wait_walk_min"]}


# ------------------------------------------------------------------ main
def build_summary():
    reg = load_register()
    fixtures = load_fixtures()
    p = base_params(reg)
    scen = {}
    rows_out = []
    asis_season = run_season(p, fixtures, levers_asis(p))
    for r in asis_season["rows"]:
        rows_out.append(("asis", r))
    for name in ("conservative", "base", "ambitious"):
        ps = scenario_params(reg, name)
        d, a, b = compare(ps, fixtures, levers_tobe(ps))
        scen[name] = d
        for r in b["rows"]:
            rows_out.append((name, r))
    summary = {
        "meta": {"title": "Allianz Arena matchday flow model, Bundesliga 2026/27 home season",
                 "data_status": "Fixtures, prices, capacity, fee rules and half-time length are sourced; flows and behaviours are assumed ranges (data/parameters.csv).",
                 "matches": len(fixtures), "parameters_sourced": sum(1 for m in reg.values() if m["status"] == "SOURCED"),
                 "parameters_assumed": sum(1 for m in reg.values() if m["status"] == "ASSUMED")},
        "asis": {k: v for k, v in asis_season.items() if k != "rows"},
        "scenarios": scen,
        "levers": lever_attribution(p, fixtures),
        "tornado": tornado(reg, fixtures),
        "monte_carlo": monte_carlo(reg, fixtures),
        "curves": curves(p, fixtures),
        "des_validation": des_halftime(p),
    }
    return summary, rows_out


def write_outputs(summary, rows_out):
    OUT_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    cols = ["scenario", "match_id", "no_shows", "resold", "empty", "attendance", "fee_revenue", "club_net_resale", "gate_mean_wait",
            "gate_p90_wait", "late_fans", "gate_fan_hours", "ht_lost_share", "ht_wait_walk", "ht_wait_all", "ht_fan_hours",
            "gross_concessions", "club_net_concessions"]
    with open(OUT_RESULTS, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for sc, r in rows_out:
            w.writerow([sc] + [r["match_id"]] + [round(r[c], 6) for c in cols[2:]])


if __name__ == "__main__":
    S, rows = build_summary()
    write_outputs(S, rows)
    a = S["asis"]
    print("=== Allianz Arena matchday flow model - Bundesliga 2026/27 (17 home matches) ===")
    print(S["meta"]["data_status"])
    print(f"As-Is: empty seats/match {a['avg_empty_per_match']:,.0f} | gate wait {a['gate_mean_wait']:.1f} min (late entrants {a['late_share']:.1%}) "
          f"| half-time walk-up wait {a['ht_wait_walk']:.1f} min, lost sales {a['ht_lost_share']:.1%}")
    for k, d in S["scenarios"].items():
        print(f"{k:12} club value EUR {d['club_value']:>10,.0f} | gross conc. +EUR {d['gross_concession_uplift']:>10,.0f} | seats recovered {d['recovered_seats']:>8,.0f} "
              f"| gate {d['gate_mean_wait'][1]:.1f} min | HT lost {d['ht_lost_share'][1]:.1%} | fan-hours saved {d['fan_hours_saved']:>9,.0f}")
    mc = S["monte_carlo"]["stats"]["club_value"]
    print(f"Monte Carlo club value: median EUR {mc['p50']:,.0f}  80% interval {mc['p10']:,.0f} - {mc['p90']:,.0f}  P(>0)={S['monte_carlo']['prob_value_positive']:.0%}")
    dv = S["des_validation"]
    print(f"Fluid vs stochastic DES (lost share): {dv['fluid_lost_share']:.1%} vs {dv['des_lost_share']:.1%};  (wait min) {dv['fluid_wait_min']:.1f} vs {dv['des_wait_min']:.1f}")
