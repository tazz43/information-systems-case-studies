#!/usr/bin/env python3
"""Hold-or-depart model for connections on the Munich-Passau corridor (standard library only).

A connection is saved only if the connecting train waits at least (primary delay - transfer buffer) minutes.
Waiting also delays everyone already on the connecting train. The decision rule compares both in passenger-minutes.
"""
import csv
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
CSV_PATH = BASE / "data" / "bavaria_rail_corridor.csv"
OUT_JSON = BASE / "data" / "rail_summary.json"

# ASSUMED (docs/03): passengers already on the connecting train, and extra delay it passes on to later trains
ONBOARD = {"low": 80, "base": 150, "high": 250}
KNOCK_ON = {"low": 1.0, "base": 1.3, "high": 1.6}
CAP = 15  # longest hold a dispatcher may grant, minutes
MAX_HOLD = 40


def load(path=CSV_PATH):
    with Path(path).open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return [{
        "id": r["train_id"], "line": r["line_type"], "leg": r["corridor_leg"], "hub": r["transfer_hub"],
        "fare": float(r["avg_fare_eur"]), "buffer": int(r["buffer_min"]), "primary": int(r["primary_delay_min"]),
        "missed_delay": int(r["delay_if_missed_min"]), "pax": int(r["transfer_pax_at_risk"]),
        "fm": r["force_majeure"] == "yes", "need": max(0, int(r["primary_delay_min"]) - int(r["buffer_min"])),
    } for r in rows]


def refund_per_pax(delay, fare, force_majeure):
    """Regulation (EU) 2021/782: 25% from 60 min, 50% from 120 min; amounts under EUR 4 are not paid."""
    if force_majeure or delay < 60:
        return 0.0
    amount = fare * (0.5 if delay >= 120 else 0.25)
    return amount if amount >= 4 else 0.0


def gain(t):
    """Passenger-minutes saved if this connection is held."""
    return t["pax"] * (t["missed_delay"] - t["need"])


def cost(t, onboard, knock_on):
    """Passenger-minutes lost on the held train and the trains behind it."""
    return t["need"] * onboard * knock_on


def run(trains, rule, cap, onboard=ONBOARD["base"], knock_on=KNOCK_ON["base"]):
    """rule: 'none' never holds, 'fixed' holds every connection within the cap, 'dss' also requires gain > cost."""
    held = []
    for t in trains:
        ok = rule != "none" and t["pax"] > 0 and t["need"] <= cap
        if ok and rule == "dss":
            ok = gain(t) > cost(t, onboard, knock_on)
        if ok:
            held.append(t["id"])
    missed = [t for t in trains if t["id"] not in held]
    kept = [t for t in trains if t["id"] in held]
    return {
        "held": held,
        "saved_pax": sum(t["pax"] for t in kept),
        "missed_pax": sum(t["pax"] for t in missed),
        "refund_eur": round(sum(t["pax"] * refund_per_pax(t["missed_delay"], t["fare"], t["fm"]) for t in missed)),
        "net_pax_min": round(sum(gain(t) - cost(t, onboard, knock_on) for t in kept)),
    }


def analyze(trains=None):
    tr = trains or load()
    policies = {
        "no_hold": run(tr, "none", 0),
        "fixed_7": run(tr, "fixed", 7),
        "fixed_cap": run(tr, "fixed", CAP),
        "dss_cap": run(tr, "dss", CAP),
        "dss_unlimited": run(tr, "dss", MAX_HOLD),
    }
    return {
        "connections": len(tr), "cap_min": CAP, "onboard": ONBOARD, "knock_on": KNOCK_ON,
        "transfer_pax_at_risk": sum(t["pax"] for t in tr),
        "min_need": min(t["need"] for t in tr), "max_need": max(t["need"] for t in tr),
        "policies": policies,
        "sensitivity_dss_cap": {
            k: run(tr, "dss", CAP, ONBOARD[o], KNOCK_ON[o]) for k, o in
            (("favourable", "low"), ("base", "base"), ("unfavourable", "high"))},
        # Hold pays off while the connecting train carries fewer passengers than this
        "break_even_onboard": {t["id"]: round(gain(t) / (t["need"] * KNOCK_ON["base"])) for t in tr if t["pax"] and t["need"]},
    }


if __name__ == "__main__":
    res = analyze()
    OUT_JSON.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(f"{res['connections']} connections, {res['transfer_pax_at_risk']} transfer passengers at risk, hold needed {res['min_need']}-{res['max_need']} min")
    for k, p in list(res["policies"].items()) + [("dss " + k, v) for k, v in res["sensitivity_dss_cap"].items()]:
        print(f"  {k:<18} held {len(p['held']):>2} | saved {p['saved_pax']:>4} | missed {p['missed_pax']:>4} | refunds EUR {p['refund_eur']:>6,} | net {p['net_pax_min']:>7,} pax-min")
    print(res["break_even_onboard"])
