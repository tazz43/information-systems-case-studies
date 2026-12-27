#!/usr/bin/env python3
"""Build data/pia.db from the CSVs and cross-check the SQL answers against data/pia_summary.json.
Fails (exit 1) if SQL and Python disagree - two independent implementations of the same numbers."""
import csv
import json
import re
import sqlite3
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA, SQL = BASE / "data", BASE / "sql"
DB = DATA / "pia.db"


def rows(name):
    with (DATA / name).open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def num(x):
    return None if x in ("", None) else float(x)


def qbounds(label):
    y, q = int(label[:4]), int(label[-1])
    m = 1 + 3 * (q - 1)
    end = (y + (m + 3 > 12), (m + 3 - 1) % 12 + 1)
    return f"{y}-{m:02d}-01", f"{end[0]}-{end[1]:02d}-01"


def named_queries():
    text = (SQL / "02_queries.sql").read_text()
    out = {}
    for block in re.split(r"\n(?=-- Q\d)", text):
        m = re.search(r"-- name: (\w+)", block)
        if m:
            out[m.group(1)] = "\n".join(l for l in block.splitlines() if not l.startswith("--")).strip().rstrip(";")
    return out


def main():
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    con.executescript((SQL / "01_schema.sql").read_text())
    ins = lambda t, cols, data: con.executemany(f"INSERT INTO {t} ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})", data)
    f = rows("fleet_registry.csv")
    ins("aircraft", ["aircraft_id", "aircraft_type", "operational_status", "grounding_reason", "total_hours_flown", "route_category"],
        [(r["aircraft_id"], r["aircraft_type"], r["operational_status"], r["grounding_reason"], int(r["total_hours_flown"]), r["route_category"]) for r in f])
    ins("grounding", ["row_no", "aircraft_id", "grounding_reason", "physical", "start_date", "end_date_exclusive", "censored", "dropped", "repaired", "cost_pkr_m"],
        [(int(r["row"]), r["aircraft_id"], r["grounding_reason"], int(r["physical"]), r["start_date"], r["end_date_exclusive"], int(r["censored"]), r["dropped"], r["repaired"], int(r["cost_pkr_m"])) for r in rows("grounding_clean.csv")])
    ins("maintenance", ["event_id", "aircraft_id", "check_type", "scheduled_date", "logged_date", "duration_days", "cost_pkr_m"],
        [(int(r["event_id"]), r["aircraft_id"], r["check_type"], r["scheduled_date"], r["logged_date"], int(r["duration_days"]), float(r["cost_pkr_m"])) for r in rows("maintenance_events.csv")])
    ins("delay", ["flight_no", "aircraft_type", "event_date", "route", "status", "delay_type", "duration_hours", "cost_pkr_m", "delay_reason"],
        [(r["flight_no"], r["aircraft_type"], r["date"], r["route"], r["status"], r["delay_type"],
          None if int(r["duration_missing"]) else float(r["duration_hours"]), None if int(r["cost_missing"]) else float(r["cost_pkr_m"]), r["delay_reason"]) for r in rows("delay_events.csv")])
    ops = rows("operations_quarterly.csv")
    ins("ops_quarter", ["quarter", "qstart", "qend", "flights_operated", "domestic_flights", "international_flights", "load_factor_pct", "on_time_pct",
                        "cancellations", "avg_turnaround_min", "rpk_millions", "ask_millions", "delay_hours", "complaints_per_1000_pax"],
        [(r["quarter"], *qbounds(r["quarter"]), *[num(r[k]) for k in ("flights_operated", "domestic_flights", "international_flights", "load_factor_pct", "on_time_pct", "cancellations", "avg_turnaround_min", "rpk_millions", "ask_millions", "delay_hours", "complaints_per_1000_pax")]) for r in ops])
    fin = rows("financials_annual.csv")
    fcols = list(fin[0].keys())
    ins("finance_year", fcols, [tuple(num(r[c]) for c in fcols) for r in fin])
    ins("parameter", ["name", "description", "unit", "low", "base", "high", "status", "source_id"],
        [(r["name"], r["description"], r["unit"], num(r["low"]), num(r["base"]), num(r["high"]), r["status"], r["source_id"]) for r in rows("parameters.csv")])
    ins("finding", ["finding_id", "rule_id", "severity", "table_name", "record", "issue", "evidence", "treatment"],
        [(r["finding_id"], r["rule_id"], r["severity"], r["table"], r["record"], r["issue"], r["evidence"], r["treatment"]) for r in rows("dq_findings.csv")])
    con.commit()

    S = json.loads((DATA / "pia_summary.json").read_text())
    Q = named_queries()
    run = lambda n: con.execute(Q[n]).fetchall()
    checks = []

    def check(name, got, want, tol=0.0):
        ok = (abs(got - want) <= tol) if isinstance(got, (int, float)) else got == want
        checks.append((name, ok, got, want))

    for y, pd_, td, _cal, av in run("q1_availability"):
        a = S["availability"]["by_year"][str(y)]
        check(f"physical aircraft-days {y}", pd_, a["physical_days"])
        check(f"technical+parts days {y}", td, a["technical_parts_days"])
        check(f"availability % {y}", av, a["availability_pct"], 0.05)
    q2 = run("q2_grounded_vs_cancel")
    for (qtr, ag, cr), want_g, want_c in zip(q2, S["availability"]["quarterly_avg_grounded_physical"], S["operations"]["cancel_rate_pct"]):
        check(f"avg grounded {qtr}", ag, want_g, 0.011)
        check(f"cancel rate {qtr}", cr, want_c, 0.051)
    m = {r[0]: r for r in run("q3_maintenance")}
    for t in "ABC":
        check(f"maintenance events {t}", m[t][1], S["maintenance"]["by_type"][t])
        check(f"maintenance cost {t}", m[t][3], S["maintenance"]["cost_by_check_pkr_m"][t], 0.05)
    check("tails without maintenance", [r[0] for r in run("q4_no_maintenance")], S["maintenance"]["tails_without"])
    check("registry/log open conflicts (Operational)", len(run("q5_status_conflict")), 3)
    pareto = {r[0]: r for r in run("q6_delay_pareto")}
    for k, v in S["delays"]["by_type"].items():
        check(f"delay events {k}", pareto[k][1], v["events"])
        check(f"delay cost {k}", pareto[k][3], v["cost_pkr_m"], 0.011)
    for (yr, imp, rep), fo in zip(run("q7_footing"), S["finance"]["footing"]):
        check(f"P&L implied net {yr}", imp, fo["implied_net"], 0.051)
    base, rev_day, cdays, addr = run("q8_model_base")[0]
    check("model base 2026 net", base, round(S["model"]["scenarios"]["base"]["total"], 2), 0.011)
    check("revenue per aircraft-day", rev_day, S["derived"]["rev_per_aircraft_day_pkr_m"], 0.0011)
    check("C-check days per year", cdays, S["derived"]["c_check_days_per_year"], 0.051)
    check("addressable days per year", addr, S["derived"]["addressable_grounding_days_per_year"], 0.51)
    check("findings in DB", con.execute("SELECT COUNT(*) FROM finding").fetchone()[0], S["dq"]["total"])
    bad = [c for c in checks if not c[1]]
    print(f"SQL vs Python cross-check: {len(checks) - len(bad)}/{len(checks)} pass")
    for n, _, g, w in bad:
        print(f"  MISMATCH {n}: sql={g} python={w}")
    con.close()
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
