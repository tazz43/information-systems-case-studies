#!/usr/bin/env python3
"""Loads parameters, fixtures and simulation output into SQLite (data/matchday.db), runs sql/02_queries.sql and
CROSS-CHECKS the SQL season totals against the Python model (data/summary.json).  Standard library only.
Run after matchday_model.py:   python3 build_db.py"""
import csv
import json
import re
import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parent
DB = BASE / "data" / "matchday.db"


def build():
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    con.executescript((BASE / "sql" / "01_schema.sql").read_text(encoding="utf-8"))
    with open(BASE / "data" / "parameters.csv", encoding="utf-8") as fh:
        con.executemany("INSERT INTO parameter VALUES (?,?,?,?,?,?,?,?,?)",
                        [(r["key"], r["group"], r["label"], r["unit"], float(r["base"]), float(r["low"]), float(r["high"]),
                          r["status"], r["source_or_rationale"]) for r in csv.DictReader(fh)])
    with open(BASE / "data" / "fixtures_2026_27.csv", encoding="utf-8") as fh:
        con.executemany("INSERT INTO fixture VALUES (?,?,?,?,?,?,?,?)",
                        [(r["match_id"], int(r["matchday"]), r["date_start"], r["date_end"], r["opponent"], r["day_type"],
                          r["kickoff"] or "TBD", r["demand_tier"]) for r in csv.DictReader(fh)])
    with open(BASE / "data" / "match_results.csv", encoding="utf-8") as fh:
        rd = csv.reader(fh)
        header = next(rd)
        con.executemany(f"INSERT INTO match_result ({','.join(header)}) VALUES ({','.join('?' * len(header))})",
                        [[row[0], row[1]] + [float(x) for x in row[2:]] for row in rd])
    con.commit()
    return con


def run_queries(con):
    text = (BASE / "sql" / "02_queries.sql").read_text(encoding="utf-8")
    blocks = re.split(r"(?m)^-- (Q\d+): ", text)[1:]
    res = {}
    for qid, body in zip(blocks[0::2], blocks[1::2]):
        title, _, sql = body.partition("\n")
        cur = con.execute(sql)
        cols = [c[0] for c in cur.description]
        data = cur.fetchall()
        res[qid] = (title.strip(), cols, data)
        print(f"\n{qid}: {title.strip()}")
        w = [max(len(str(c)), *(len(str(r[i])) for r in data)) for i, c in enumerate(cols)]
        print("  " + " | ".join(str(c).ljust(x) for c, x in zip(cols, w)))
        for r in data:
            print("  " + " | ".join(str(v).ljust(x) for v, x in zip(r, w)))
    return res


def cross_check(res):
    S = json.loads((BASE / "data" / "summary.json").read_text(encoding="utf-8"))
    ok = True
    q2 = {r[0]: r for r in res["Q2"][2]}
    for name, d in S["scenarios"].items():
        r = q2[name]
        m = abs(r[1] - d["club_value"]) <= 1 and abs(r[2] - d["gross_concession_uplift"]) <= 1 and abs(r[3] - d["recovered_seats"]) <= 1
        ok &= m
        print(f"  [{'OK ' if m else 'FAIL'}] {name:12} SQL club value {r[1]:>10,.0f} vs Python {d['club_value']:>10,.0f}")
    q1 = {r[0]: r for r in res["Q1"][2]}
    m = abs(q1["asis"][1] - S["asis"]["avg_empty_per_match"]) <= 1
    ok &= m
    print(f"  [{'OK ' if m else 'FAIL'}] As-Is average empty seats SQL {q1['asis'][1]:,.0f} vs Python {S['asis']['avg_empty_per_match']:,.0f}")
    dq = sum(r[1] for r in res["Q8"][2])
    ok &= dq == 0
    print(f"  [{'OK ' if dq == 0 else 'FAIL'}] data-quality violations: {dq}")
    return ok


if __name__ == "__main__":
    c = build()
    r = run_queries(c)
    print("\nCross-check SQL vs Python model:")
    raise SystemExit(0 if cross_check(r) else 1)
