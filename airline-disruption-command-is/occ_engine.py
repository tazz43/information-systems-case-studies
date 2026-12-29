#!/usr/bin/env python3
"""
Airline disruption decision support (Python standard library + SQLite).

Question: after a bad morning at the hub, which departures should wait for late
connecting passengers, and when is a spare aircraft worth its cost?

Every tail in the data flies into MUC first and leaves MUC second. A decision
(hold minutes, spare aircraft) is taken only on that second leg, so tails do not
influence each other's cost and the best plan can be found tail by tail.
All times are minutes after midnight in Munich local time.
"""
import csv
import json
import math
import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
DB_PATH = DATA / "occ.sqlite3"
OUT_JSON = DATA / "occ_summary.json"

PARAMS = {
    "severity": 1.0,                                # multiplies every initial delay
    "claim_uptake": 0.45,                           # share of eligible passengers who claim
    "delay_cost": {"A320": 40, "A350": 100},        # EUR per minute of arrival delay
    "swap_cost": {"A320": 14000, "A350": 22000},    # EUR per spare aircraft used
    "standby": {"A320": 1, "A350": 1},              # spare aircraft at MUC
    "max_hold": 60,                                 # longest hold allowed, minutes
    "cancel_care": {"A320": 180, "A350": 320},      # EUR per passenger of a cancelled leg
}
HOLD_STEP = 5
RULES = {"exact_rule": (30, 0), "buffer_rule": (30, 15)}   # (longest shortfall to wait for, safety margin), minutes
TRAIN = range(1, 401)            # scenarios used to choose a plan
TEST = range(100_001, 102_001)   # different scenarios used to judge it

SCHEMA = """
DROP TABLE IF EXISTS pax_connections; DROP TABLE IF EXISTS standby_fleet; DROP TABLE IF EXISTS flight_legs;
CREATE TABLE flight_legs (
    leg_id TEXT PRIMARY KEY, tail_id TEXT NOT NULL, seq_on_tail INTEGER NOT NULL, flight_no TEXT NOT NULL,
    origin TEXT NOT NULL, dest TEXT NOT NULL, aircraft_type TEXT NOT NULL,
    sched_dep_min INTEGER NOT NULL, sched_arr_min INTEGER NOT NULL CHECK (sched_arr_min > sched_dep_min),
    min_turnaround_min INTEGER NOT NULL, pax_onboard INTEGER NOT NULL, distance_km INTEGER NOT NULL,
    crew_id TEXT NOT NULL, crew_report_min INTEGER NOT NULL, sectors_planned INTEGER NOT NULL,
    extra_pilots INTEGER NOT NULL, initial_delay_min INTEGER NOT NULL,
    extraordinary_exempt TEXT NOT NULL CHECK (extraordinary_exempt IN ('yes', 'no')), disruption_cause TEXT,
    UNIQUE (tail_id, seq_on_tail)
);
CREATE TABLE pax_connections (
    conn_id TEXT PRIMARY KEY,
    inbound_leg TEXT NOT NULL REFERENCES flight_legs(leg_id), outbound_leg TEXT NOT NULL REFERENCES flight_legs(leg_id),
    pax_connecting INTEGER NOT NULL, mct_min INTEGER NOT NULL, rebook_hotel_eur_per_pax INTEGER NOT NULL,
    itinerary_km INTEGER NOT NULL
);
"""
# Ground time is derived from the timetable, never typed in separately.
LEGS_SQL = """
SELECT *, sched_dep_min - LAG(sched_arr_min) OVER (PARTITION BY tail_id ORDER BY seq_on_tail) AS ground_min
FROM flight_legs ORDER BY tail_id, seq_on_tail
"""


def build_db(path=DB_PATH):
    con = sqlite3.connect(str(path))
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SCHEMA)
    for table, name in (("flight_legs", "flight_schedule.csv"), ("pax_connections", "pax_connections.csv")):
        with (DATA / name).open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        cols = list(rows[0])
        con.executemany(f"INSERT INTO {table} ({','.join(cols)}) VALUES ({','.join(':' + c for c in cols)})", rows)
    con.commit()
    return con


def load(con):
    """Return ({tail: [legs in order]}, [connections]) after checking the structure the optimiser relies on."""
    tails = {}
    for row in con.execute(LEGS_SQL):
        tails.setdefault(row["tail_id"], []).append(dict(row))
    conns = [dict(r) for r in con.execute("SELECT * FROM pax_connections ORDER BY conn_id")]
    first = {legs[0]["leg_id"] for legs in tails.values()}
    second = {legs[1]["leg_id"] for legs in tails.values()}
    for legs in tails.values():
        assert legs[0]["dest"] == "MUC" and legs[1]["origin"] == "MUC"
        assert all(l["ground_min"] >= l["min_turnaround_min"] for l in legs[1:])
    assert all(c["inbound_leg"] in first and c["outbound_leg"] in second for c in conns)
    return tails, conns


# ---------- Rules ----------

# ORO.FTL.205(b)(1) Table 2: (first minute, last minute, limit for 1-2 sectors). All other start times: 11:00.
FDP_TABLE = [(300, 314, 720), (315, 329, 735), (330, 344, 750), (345, 359, 765), (360, 809, 780), (810, 839, 765),
             (840, 869, 750), (870, 899, 735), (900, 929, 720), (930, 959, 705), (960, 989, 690), (990, 1019, 675)]
FDP_IN_FLIGHT_REST = {1: 960, 2: 1020}   # CS FTL.1.205(c)(2), class 1 rest facility


def max_fdp(report, sectors, extra_pilots=0):
    """Longest planned flight duty period in minutes."""
    if extra_pilots:
        return FDP_IN_FLIGHT_REST[extra_pilots]
    start = report % 1440
    base = next((limit for a, b, limit in FDP_TABLE if a <= start <= b), 660)
    return max(540, base - 30 * max(0, sectors - 2))


def discretion(extra_pilots):
    """Commander's discretion, ORO.FTL.205(f): 2 hours, or 3 with an augmented crew."""
    return 180 if extra_pilots else 120


def eu261(km, delay=None):
    """Compensation per passenger (Regulation 261/2004 Art. 7). delay=None means cancelled or stranded overnight."""
    if delay is not None and delay < 180:
        return 0
    if km <= 1500:
        return 250
    if km <= 3500:
        return 400
    return 300 if delay is not None and delay < 240 else 600


# ---------- Random scenarios (same generator in the dashboard, so both give the same numbers) ----------

def _generator(seed):
    a = seed & 0xFFFFFFFF
    while True:                                      # mulberry32
        a = (a + 0x6D2B79F5) & 0xFFFFFFFF
        t = ((a ^ (a >> 15)) * (1 | a)) & 0xFFFFFFFF
        t = ((t + (((t ^ (t >> 7)) * (61 | t)) & 0xFFFFFFFF)) & 0xFFFFFFFF) ^ t
        yield ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296


def _round(x):
    return math.floor(x + 0.5)


def scenario(tails, seed):
    """Per leg: (initial-delay factor, turnaround overrun, en-route variation)."""
    u = _generator(seed)

    def gauss(sd):
        a, b = max(1e-7, next(u)), next(u)
        return sd * math.sqrt(-2 * math.log(a)) * math.cos(2 * math.pi * b)
    return {l["leg_id"]: (max(0.65, min(1.45, 1 + gauss(0.14))), max(0, _round(gauss(7))), _round(gauss(8)))
            for legs in tails.values() for l in legs}


EXPECTED = None   # "no surprises" scenario


# ---------- Simulation ----------

def initial_delay(leg, p, noise):
    return _round(leg["initial_delay_min"] * p["severity"] * (noise[leg["leg_id"]][0] if noise else 1))


def inbound_delays(tails, p, noise):
    """Arrival delay of each tail's first leg. No decision changes these."""
    out = {}
    for legs in tails.values():
        l = legs[0]
        out[l["leg_id"]] = max(0, initial_delay(l, p, noise) + (noise[l["leg_id"]][2] if noise else 0))
    return out


def run_tail(legs, conns, first_legs, inbound, p, noise, hold=0, swap=False):
    """Simulate one aircraft's day. Costs of a connection belong to the tail of its outbound leg."""
    cost = dict.fromkeys(("delay", "rebooking", "eu261", "cancel_care", "swap"), 0)
    rows, links, statutory, prev, cancelled = [], [], 0, 0, False
    report, sectors = legs[0]["crew_report_min"], legs[0]["sectors_planned"]
    for i, l in enumerate(legs):
        lid, kind = l["leg_id"], l["aircraft_type"]
        exempt = l["extraordinary_exempt"] == "yes"
        overrun, enroute = noise[lid][1:] if noise else (0, 0)
        own_delay = initial_delay(l, p, noise)
        if i == 0:
            dep = own_delay
        elif i == 1 and swap:                       # fresh aircraft and reserve crew
            dep, cancelled = own_delay + hold, False
            report, sectors = l["sched_dep_min"] - 60, len(legs) - 1
            cost["swap"] += p["swap_cost"][kind]
        else:
            if l["crew_id"] != legs[i - 1]["crew_id"]:
                report, sectors = l["crew_report_min"], l["sectors_planned"]
            slack = l["ground_min"] - l["min_turnaround_min"] - overrun
            dep = max(0, prev - slack) + own_delay + (hold if i == 1 else 0)
        limit = max_fdp(report, sectors, l["extra_pilots"])
        duty = l["sched_arr_min"] + dep - report    # judged before departure
        cancelled = cancelled or duty > limit + discretion(l["extra_pilots"])
        arr = max(0, dep + enroute)

        payable = l["pax_onboard"]
        for c in conns:
            if c["inbound_leg"] == lid:             # judged on their final arrival instead
                payable -= c["pax_connecting"]
            if c["outbound_leg"] == lid and not cancelled:
                src = first_legs[c["inbound_leg"]]
                transfer = l["sched_dep_min"] + dep - src["sched_arr_min"] - inbound[c["inbound_leg"]]
                missed = transfer < c["mct_min"]
                links.append({"conn_id": c["conn_id"], "pair": f"{src['flight_no']} → {l['flight_no']}", "pax": c["pax_connecting"],
                              "transfer": transfer, "mct": c["mct_min"], "missed": missed})
                if missed:
                    payable -= c["pax_connecting"]
                    cost["rebooking"] += c["pax_connecting"] * c["rebook_hotel_eur_per_pax"]
                    if src["extraordinary_exempt"] != "yes":
                        statutory += c["pax_connecting"] * eu261(c["itinerary_km"])
        if cancelled:
            cost["cancel_care"] += payable * p["cancel_care"][kind]
        else:
            cost["delay"] += arr * p["delay_cost"][kind]
        if not exempt:
            statutory += payable * eu261(l["distance_km"], None if cancelled else arr)
        rows.append({"leg_id": lid, "flight": l["flight_no"], "dep_delay": dep, "arr_delay": arr, "duty": duty, "limit": limit,
                     "discretion": duty > limit, "cancelled": cancelled, "hold": hold if i == 1 else 0, "swapped": swap and i >= 1})
        prev = arr
    cost["eu261"] = statutory * p["claim_uptake"]
    return {"cost": sum(cost.values()), "parts": cost, "statutory": statutory, "legs": rows, "links": links}


def simulate(tails, conns, plan, p, noise=EXPECTED):
    """plan: {tail: (hold minutes, spare aircraft used)}; tails not named are left alone."""
    inbound = inbound_delays(tails, p, noise)
    first_legs = {legs[0]["leg_id"]: legs[0] for legs in tails.values()}
    res = {t: run_tail(legs, conns, first_legs, inbound, p, noise, *plan.get(t, (0, False))) for t, legs in tails.items()}
    links = [k for r in res.values() for k in r["links"]]
    rows = [k for r in res.values() for k in r["legs"]]
    return {"cost": sum(r["cost"] for r in res.values()), "statutory": sum(r["statutory"] for r in res.values()),
            "parts": {k: sum(r["parts"][k] for r in res.values()) for k in ("delay", "rebooking", "eu261", "cancel_care", "swap")},
            "missed": sum(k["pax"] for k in links if k["missed"]), "cancelled": sum(k["cancelled"] for k in rows),
            "legs": rows, "links": links}


# ---------- Decisions ----------

def optimise(tails, conns, p, seeds=TRAIN):
    """Lowest average cost over the training scenarios, for every hold length (5-minute steps) and spare aircraft."""
    noises = [scenario(tails, s) for s in seeds]
    inbounds = [inbound_delays(tails, p, n) for n in noises]
    first_legs = {legs[0]["leg_id"]: legs[0] for legs in tails.values()}
    plan, offers = {}, []
    for t, legs in tails.items():
        best = {}
        for swap in (False, True):
            for hold in range(0, p["max_hold"] + 1, HOLD_STEP):
                mean = sum(run_tail(legs, conns, first_legs, i, p, n, hold, swap)["cost"] for i, n in zip(inbounds, noises)) / len(noises)
                if swap not in best or mean < best[swap][0] - 1e-9:
                    best[swap] = (mean, hold)
        kind = legs[1]["aircraft_type"]
        plan[t] = (best[False][1], False)
        offers.append({"tail": t, "flight": legs[1]["flight_no"], "type": kind, "hold": best[True][1],
                       "worth": best[False][0] - best[True][0] + p["swap_cost"][kind]})   # most a spare may cost here
    holds_only = dict(plan)
    offers.sort(key=lambda o: -o["worth"])
    for kind, count in p["standby"].items():
        for o in [o for o in offers if o["type"] == kind and o["worth"] > p["swap_cost"][kind]][:count]:
            plan[o["tail"]] = (o["hold"], True)
    return {"plan": plan, "holds_only": holds_only, "offers": offers}


def simple_rule(tails, conns, p, limit, margin):
    """What a controller could do by hand: if a connection is short by up to `limit` minutes, wait that long plus a margin."""
    plan = {}
    now = {k["conn_id"]: k for k in simulate(tails, conns, {}, p)["links"]}
    for t, legs in tails.items():
        need = [k["mct"] - k["transfer"] for c in conns if c["outbound_leg"] == legs[1]["leg_id"]
                for k in [now.get(c["conn_id"])] if k and k["missed"]]
        need = [n for n in need if n <= limit]
        plan[t] = (min(max(need) + margin, p["max_hold"]) if need else 0, False)
    return plan


def evaluate(tails, conns, plans, p, seeds=TEST):
    """Judge each plan on the same unseen scenarios."""
    noises = [scenario(tails, s) for s in seeds]
    runs = {name: [simulate(tails, conns, plan, p, n) for n in noises] for name, plan in plans.items()}
    base = [r["cost"] for r in runs["nothing"]]
    out = {}
    for name, rs in runs.items():
        costs = [r["cost"] for r in rs]
        s, n = sorted(costs), len(costs)
        better = sum(c < b - 1e-6 for c, b in zip(costs, base))
        worse = sum(c > b + 1e-6 for c, b in zip(costs, base))
        out[name] = {"mean": round(sum(costs) / n), "p10": round(s[n // 10]), "p50": round(s[n // 2]), "p90": round(s[9 * n // 10]),
                     "missed": round(sum(r["missed"] for r in rs) / n, 1), "cancelled": round(sum(r["cancelled"] for r in rs) / n, 2),
                     "better_pct": round(100 * better / n, 1), "same_pct": round(100 * (n - better - worse) / n, 1), "worse_pct": round(100 * worse / n, 1)}
    return out


def study(tails, conns, p, seeds=TEST):
    o = optimise(tails, conns, p)
    rules = {name: simple_rule(tails, conns, p, *setting) for name, setting in RULES.items()}
    plans = {"nothing": {}, **rules, "holds_only": o["holds_only"], "best_plan": o["plan"]}
    return {**o, "rules": rules, "results": evaluate(tails, conns, plans, p, seeds)}


def with_params(**changes):
    return {**PARAMS, **changes}


def main():
    con = build_db()
    tails, conns = load(con)
    con.close()
    out = {"parameters": PARAMS, "severity": {}, "sensitivity": {}}
    for s in (1.0, 1.2, 1.4, 1.6):
        out["severity"][str(s)] = study(tails, conns, with_params(severity=s))
    cases = {
        "base": {}, "delay cost halved": {"delay_cost": {"A320": 20, "A350": 50}}, "delay cost doubled": {"delay_cost": {"A320": 80, "A350": 200}},
        "delay cost 166 EUR for all": {"delay_cost": {"A320": 166, "A350": 166}},
        "25% claim": {"claim_uptake": 0.25}, "everyone claims": {"claim_uptake": 1.0}, "holds up to 30 min": {"max_hold": 30},
    }
    for name, change in cases.items():
        r = study(tails, conns, with_params(**change), range(100_001, 100_501))
        out["sensitivity"][name] = {"plan": r["plan"], "best_offer": r["offers"][0], "results": r["results"]}
    OUT_JSON.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    for s, r in out["severity"].items():
        res = r["results"]
        act = {t: f"{h} min" + (" + spare" if sw else "") for t, (h, sw) in r["plan"].items() if h or sw}
        print(f"severity {s}: " + " | ".join(f"{k} {v['mean']:,}" for k, v in res.items()), "|", act)


if __name__ == "__main__":
    main()
