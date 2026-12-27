#!/usr/bin/env python3
"""
ETL step: re-derive tables from the raw PDF exports in raw_pia/PIA/Data/ and
verify the curated CSVs against them.

  * Maintenance History  -> data/maintenance_events.csv   (new; 294 events were never loaded before)
  * Delay History        -> adds duration_missing / cost_missing flags to data/delay_events.csv
                            (a blank in the PDF used to become 0.0, which silently reads as "no cost")
  * Groundings           -> verifies row count and cost total against data/grounding_events.csv

Needs `pdftotext` (poppler). The committed CSVs are the outputs, so analysis does not need it.
Usage: python3 etl_extract.py
"""
import csv
import datetime as dt
import re
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
RAW = BASE / "raw_pia" / "PIA" / "Data"
DATA = BASE / "data"


def pdf_text(name: str) -> list[str]:
    out = subprocess.run(["pdftotext", "-layout", str(RAW / name), "-"],
                         capture_output=True, text=True, check=True).stdout
    return out.splitlines()


def dmy(s: str) -> str:
    d, m, y = s.split("-")
    return f"{2000 + int(y):04d}-{int(m):02d}-{int(d):02d}"


TYPE_MAP = {"Airbus A320": "A320-200", "B777-200ER": "B777-200ER", "ATR42-500": "ATR42-500"}


def extract_maintenance() -> list[dict]:
    rx = re.compile(r"^(P[AK]-?\d+)\s+(.+?)\s+Type\s+([ABC])\s+(\d{1,2}-\d{1,2}-\d{2})\s+"
                    r"(\d{1,2}-\d{1,2}-\d{2})\s+(\d+)\s+([\d.]+)\s*$")
    rows = []
    for ln in pdf_text("Maintenance His(mod2).pdf"):
        m = rx.match(ln.strip())
        if not m:
            continue
        raw_id, typ, check, sched, logged, dur, cost = m.groups()
        rows.append({
            "event_id": len(rows) + 1,
            "raw_aircraft_id": raw_id,
            "aircraft_id": "PA-" + raw_id.split("-")[1],      # canonical key (PK-nnn -> PA-nnn)
            "aircraft_type_in_log": TYPE_MAP[typ],
            "check_type": check,
            "scheduled_date": dmy(sched),
            "logged_date": dmy(logged),
            "duration_days": int(dur),
            "cost_pkr_m": float(cost),
        })
    return rows


def extract_delay_flags() -> None:
    """Flag blanks in the source PDF. Values/dates are verified against the curated CSV."""
    rx = re.compile(r"^(P[IK]A?-?\d+)\s+(A320-200|B777-200ER|ATR42-500)\s+(\d{1,2}-\d{1,2}-\d{2})\s+(\S+)\s+"
                    r"(Delayed|Cancelled)\s+(Bad Weather|Technical|Bird Strike|Operational|External|Crew-Related)\s*(.*)$")
    src = []
    for ln in pdf_text("Delay History(mod2).pdf"):
        m = rx.match(ln.strip())
        if m:
            src.append(m.groups())
    path = DATA / "delay_events.csv"
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    base_cols = [c for c in rows[0].keys() if c not in ("duration_missing", "cost_missing")]
    assert len(src) == len(rows), f"delay rows: pdf {len(src)} vs csv {len(rows)}"
    for s, r in zip(src, rows):
        assert dmy(s[2]) == r["date"] and s[4] == r["status"] and s[5] == r["delay_type"], r
        toks = []
        for t in s[6].split():
            if re.fullmatch(r"\d+(\.\d+)?", t):
                toks.append(float(t))
            else:
                break
        dur, cost = float(r["duration_hours"]), float(r["cost_pkr_m"])
        if len(toks) >= 2:
            dm, cm = 0, 0
        elif len(toks) == 1:
            t = toks[0]
            if t == cost and t != dur:
                dm, cm = 1, 0
            else:
                dm, cm = 0, 1
        else:
            dm, cm = 1, 1
        r["duration_missing"], r["cost_missing"] = dm, cm
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=base_cols + ["duration_missing", "cost_missing"])
        w.writeheader()
        w.writerows(rows)
    print(f"delay_events.csv: {len(rows)} rows verified vs PDF; "
          f"{sum(int(r['duration_missing']) for r in rows)} blank durations, "
          f"{sum(int(r['cost_missing']) for r in rows)} blank costs flagged")


def verify_groundings() -> None:
    costs = []
    for ln in pdf_text("Groundings(mod2).pdf"):
        s = ln.strip()
        if re.match(r"^P[AI][A-Z]?-?\d+", s):
            m = re.search(r"(\d+)\s*$", s)
            if m:
                costs.append(int(m.group(1)))
    rows = list(csv.DictReader((DATA / "grounding_events.csv").open(encoding="utf-8")))
    got = sorted(int(r["cost_pkr_m"]) for r in rows)
    assert sorted(costs) == got, "grounding costs differ from the PDF"
    print(f"grounding_events.csv: {len(rows)} rows, cost total {sum(got):,} PKR M match the PDF")


def main() -> int:
    m = extract_maintenance()
    with (DATA / "maintenance_events.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(m[0].keys()))
        w.writeheader()
        w.writerows(m)
    print(f"maintenance_events.csv: {len(m)} events written")
    extract_delay_flags()
    verify_groundings()
    return 0


if __name__ == "__main__":
    sys.exit(main())
