#!/usr/bin/env python3
"""Emergency routing model for Lower Bavaria: 116 117 steering, pre-alert and IVENA rebalancing (standard library only).

Waits are not typed in. They follow from how full a department is, using the wait-versus-load relation in the
As-Is cases. A diverted patient also spends extra time in the ambulance, so a transfer counts only if
extra transport + wait there < wait at Klinikum Passau.
"""
import csv
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
CSV_PATH = BASE / "data" / "niederbayern_zna_cases.csv"
OUT_JSON = BASE / "data" / "niederbayern_summary.json"

PASSAU, VILS, ROTT, FREY, DEGG = ("Klinikum Passau", "Krankenhaus Vilshofen", "Krankenhaus Rotthalmünster",
                                  "Krankenhaus Freyung", "DONAUISAR Deggendorf")
KVB = "KVB 116 117"
HOSPITALS = [PASSAU, VILS, ROTT, FREY, DEGG]
# ASSUMED (docs/05)
EXTRA_TRANSPORT = {VILS: 22, ROTT: 30, FREY: 30, DEGG: 40}   # extra minutes compared with going to Passau
START_LOAD = {VILS: 85, ROTT: 85, FREY: 80, DEGG: 95}        # % occupancy, from the As-Is cases
LOAD_PER_CASE = {PASSAU: 2.5, VILS: 5, ROTT: 4, FREY: 5, DEGG: 3}  # % points one case adds or frees
RED_WAIT_WITH_PREALERT = 0                                    # design target: team is waiting at the door
MIN_GAIN = 5                                                  # minutes a transfer must save
# (load %, wait min) per triage level, averaged from the As-Is cases
WAIT_CURVE = {
    2: [(85, 8), (95, 9), (115, 24), (120, 26.3)],
    3: [(80, 20), (85, 22), (110, 43), (115, 50.5)],
    4: [(85, 60), (110, 123), (115, 135), (120, 142)],
    5: [(85, 80), (115, 158)],
}
STEPS = {  # which measures are active: (116 117 steering, pre-alert, rebalancing)
    "as_is": (0, 0, 0), "deflect": (1, 0, 0), "prealert": (1, 1, 0), "rebalance": (1, 1, 1), "rebalance_only": (0, 0, 1)}


def load(path=CSV_PATH):
    with Path(path).open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return [{
        "id": r["case_id"], "pzc": r["pzc_code"], "spec": r["rmi_specialty"], "mts": int(r["mts_level"]),
        "color": r["mts_color"], "target": int(r["mts_target_min"]), "age": int(r["age_years"]),
        "origin": r["default_hospital"], "load": int(r["load_at_arrival_pct"]), "wait0": int(r["as_is_wait_min"]),
        "ambulatory": r["eligible_116117"] == "yes",
    } for r in rows]


def wait(level, load_pct):
    """Expected wait at a given occupancy (piecewise linear, extended beyond the last points, never below 3 min)."""
    pts = WAIT_CURVE[level]
    i = next((k for k in range(1, len(pts) - 1) if load_pct <= pts[k][0]), len(pts) - 1)
    (x0, y0), (x1, y1) = pts[i - 1], pts[i]
    return max(3.0, y0 + (y1 - y0) * (load_pct - x0) / (x1 - x0))


def capable(case):
    """Hospitals that may take this patient."""
    s = case["spec"]
    if case["age"] < 16:
        return [PASSAU]
    if "Stroke" in s or "Neuro" in s or "Cardiac" in s:
        return [PASSAU, ROTT, DEGG]
    if "Trauma" in s and case["mts"] <= 2:
        return [PASSAU, ROTT, DEGG]
    return HOSPITALS


def simulate(cases, step, load_factor=1.0, transport_factor=1.0):
    deflect, prealert, rebalance = STEPS[step]
    dest = {c["id"]: c["origin"] for c in cases}
    if deflect:
        for c in cases:
            if c["ambulatory"]:
                dest[c["id"]] = KVB
    freed = lambda: sum(1 for c in cases if c["origin"] == PASSAU and dest[c["id"]] != PASSAU)
    added = lambda h: sum(1 for c in cases if c["origin"] != h and dest[c["id"]] == h)

    def expected(c, h):
        if c["mts"] == 1:
            return float(RED_WAIT_WITH_PREALERT if prealert else c["wait0"])
        if h == PASSAU:
            # keep the case's own deviation from the curve, move along the curve as the department empties
            load_now = c["load"] - freed() * LOAD_PER_CASE[PASSAU] * load_factor
            return max(3.0, c["wait0"] + wait(c["mts"], load_now) - wait(c["mts"], c["load"]))
        if h == c["origin"]:
            return max(3.0, c["wait0"] + added(h) * LOAD_PER_CASE[h] * load_factor * 0.5)
        return wait(c["mts"], START_LOAD[h] + (added(h) + (dest[c["id"]] != h)) * LOAD_PER_CASE[h] * load_factor)

    if rebalance:
        # least urgent first: moving stable patients frees Passau for the critical ones. Red is never diverted.
        for c in sorted((c for c in cases if c["origin"] == PASSAU and c["mts"] > 1 and dest[c["id"]] == PASSAU),
                        key=lambda c: (-c["mts"], c["id"])):
            stay = expected(c, PASSAU)
            opts = [(EXTRA_TRANSPORT[h] * transport_factor + expected(c, h), h) for h in capable(c) if h != PASSAU]
            if opts and min(opts)[0] <= stay - MIN_GAIN:
                dest[c["id"]] = min(opts)[1]

    rows = []
    for c in cases:
        h = dest[c["id"]]
        moved = h != c["origin"] and h != KVB
        w = None if h == KVB else round(expected(c, h), 1)
        extra = EXTRA_TRANSPORT[h] * transport_factor if moved else 0
        rows.append({"id": c["id"], "dest": h, "wait": w, "extra": extra, "total": None if w is None else round(w + extra, 1),
                     "moved": moved, "breach": w is not None and w > c["target"]})
    zna = [(c, r) for c, r in zip(cases, rows) if r["dest"] != KVB]
    mean = lambda v: round(sum(v) / len(v), 1) if v else 0
    return {
        "rows": rows,
        "zna_cases": len(zna), "deflected": len(cases) - len(zna), "moved": sum(r["moved"] for r in rows),
        "breaches": sum(r["breach"] for r in rows),
        "within_target_pct": round(100 * sum(not r["breach"] for _, r in zna) / len(zna), 1),
        "critical_wait": mean([r["total"] for c, r in zna if c["mts"] <= 2]),
        "yellow_time": mean([r["total"] for c, r in zna if c["mts"] == 3]),
        "passau_cases": sum(r["dest"] == PASSAU for r in rows),
        "load": {h: sum(r["dest"] == h for r in rows) for h in HOSPITALS + [KVB]},
    }


# Destinations proposed in the first version for urgent patients; checked here against transport time
FIRST_VERSION = {"NB-04": ROTT, "NB-05": DEGG, "NB-13": ROTT, "NB-19": VILS}


def check_first_version(cases):
    out = []
    for c in cases:
        h = FIRST_VERSION.get(c["id"])
        if h:
            there = EXTRA_TRANSPORT[h] + (0 if c["mts"] == 1 else round(wait(c["mts"], START_LOAD[h])))
            out.append({"id": c["id"], "case": f"{c['spec']}, {c['color']}", "to": h, "wait_passau": c["wait0"],
                        "transport_plus_wait": there, "capable": h in capable(c)})
    return out


def analyze(cases=None):
    ca = cases or load()
    drop = lambda r: {k: v for k, v in r.items() if k != "rows"}
    return {
        "total_cases": len(ca),
        "steps": {s: drop(simulate(ca, s)) for s in STEPS},
        "sensitivity": {
            "small effect of each case (x0.5)": drop(simulate(ca, "rebalance", 0.5)),
            "large effect of each case (x1.5)": drop(simulate(ca, "rebalance", 1.5)),
            "short transfers (x0.5)": drop(simulate(ca, "rebalance", 1, 0.5)),
            "long transfers (x1.5)": drop(simulate(ca, "rebalance", 1, 1.5)),
        },
        # how many patients benefit from a transfer when the other hospital is closer than assumed
        "transfer_sweep": [{"transport_pct": f, **{k: simulate(ca, s, 1, f / 100)["moved"] for k, s in
                            (("with_116117", "rebalance"), ("without_116117", "rebalance_only"))}} for f in range(0, 151, 25)],
        "first_version_urgent_transfers": check_first_version(ca),
    }


if __name__ == "__main__":
    res = analyze()
    OUT_JSON.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    for group in ("steps", "sensitivity"):
        for s, r in res[group].items():
            print(f"{s:<34} ZNA {r['zna_cases']:>2} | 116117 {r['deflected']} | moved {r['moved']:>2} | breaches {r['breaches']:>2} ({r['within_target_pct']}% in target) | critical {r['critical_wait']} | yellow {r['yellow_time']} | Passau {r['passau_cases']}")
    for r in res["first_version_urgent_transfers"]:
        print(r)
    print(res["transfer_sweep"])
