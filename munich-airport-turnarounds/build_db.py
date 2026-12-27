#!/usr/bin/env python3
"""
Builds data/muc_acdm.db (SQLite) from the CSVs, runs sql/02_queries.sql and
CROSS-CHECKS the SQL results against the Python model (data/muc_summary.json).
Standard library only.   Run:  python3 build_db.py   (after analyze_turnarounds.py)
"""
import csv
import json
import re
import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parent
DB = BASE / "data" / "muc_acdm.db"


def yn(v):  # 'yes'/'no' -> 1/0
    return 1 if v.strip().lower() == "yes" else 0


def build():
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    con.executescript((BASE / "sql" / "01_schema.sql").read_text(encoding="utf-8"))

    with (BASE / "data" / "airports.csv").open(encoding="utf-8") as fh:
        con.executemany("INSERT INTO airport VALUES (?,?,?,?,?)",
                        [(r["iata"], r["name"], float(r["lat"]), float(r["lon"]), yn(r["in_eu"]))
                         for r in csv.DictReader(fh)])

    with (BASE / "data" / "muc_turnaround_wave.csv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    con.executemany("INSERT OR IGNORE INTO stand VALUES (?,?)", [(int(r["stand"]), r["terminal"]) for r in rows])
    con.executemany("INSERT INTO flight VALUES (?,?,?,?,?,?,?)",
                    [(r["flight_id"], r["route"].split("-")[1], int(r["distance_km"]), yn(r["intra_eu"]),
                      int(r["stand"]), int(r["pax_total"]), int(r["pax_connecting"])) for r in rows])
    # tobt_updated_on_time: yes -> 1 (on time), no -> 0 (missed)
    con.executemany("INSERT INTO turnaround VALUES (?,?,?,?,?)",
                    [(r["flight_id"], int(r["inbound_delay_min"]), yn(r["tobt_updated_on_time"]),
                      int(r["turnaround_delay_min"]), int(r["arrival_delay_min"])) for r in rows])
    con.executemany("INSERT INTO delay_event VALUES (?,?,?)",
                    [(r["flight_id"], r["iata_delay_code"], int(r["extraordinary_min"])) for r in rows])
    con.commit()
    return con


def run_queries(con):
    text = (BASE / "sql" / "02_queries.sql").read_text(encoding="utf-8")
    blocks = re.split(r"(?m)^-- (Q\d+): ", text)[1:]
    results = {}
    for qid, body in zip(blocks[0::2], blocks[1::2]):
        title, _, sql = body.partition("\n")
        cur = con.execute(sql)
        cols = [c[0] for c in cur.description]
        data = cur.fetchall()
        results[qid] = (title.strip(), cols, data)
        print(f"\n{qid}: {title.strip()}")
        widths = [max(len(str(c)), *(len(str(r[i])) for r in data)) for i, c in enumerate(cols)]
        print("  " + " | ".join(str(c).ljust(w) for c, w in zip(cols, widths)))
        for r in data:
            print("  " + " | ".join(str(v).ljust(w) for v, w in zip(r, widths)))
    return results


def cross_check(results):
    s = json.loads((BASE / "data" / "muc_summary.json").read_text(encoding="utf-8"))
    sql_q1 = {r[0]: r for r in results["Q1"][2]}
    ok = True
    for name, v in s["scenarios"].items():
        r = sql_q1[name]
        match = (r[1] == s["as_is"]["exposure_eur"] and r[2] == v["exposure_eur"] and r[4] == v["liable_flights"])
        ok &= match
        print(f"  [{'OK ' if match else 'FAIL'}] scenario {name:12} SQL tobe_eur={r[2]:>8,} vs Python {v['exposure_eur']:>8,}")
    be = results["Q6"][2][-1][4]
    m = be == s["break_even"]["min_recovery_for_zero_exposure_min"]
    ok &= m
    print(f"  [{'OK ' if m else 'FAIL'}] break-even SQL {be} min vs Python {s['break_even']['min_recovery_for_zero_exposure_min']} min")
    dq = sum(r[1] for r in results["Q8"][2])
    ok &= dq == 0
    print(f"  [{'OK ' if dq == 0 else 'FAIL'}] data-quality violations: {dq}")
    return ok


if __name__ == "__main__":
    connection = build()
    res = run_queries(connection)
    print("\nCross-check SQL vs Python model:")
    raise SystemExit(0 if cross_check(res) else 1)
