#!/usr/bin/env python3
"""Builds the standalone dashboard.html from the CSV + muc_summary.json so numbers can never drift from the model.
Run after analyze_turnarounds.py:   python3 build_dashboard.py"""
import csv
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
summary = json.loads((BASE / "data" / "muc_summary.json").read_text(encoding="utf-8"))
with (BASE / "data" / "muc_turnaround_wave.csv").open(encoding="utf-8") as fh:
    flights = [{
        "id": r["flight_id"], "route": r["route"], "term": r["terminal"], "km": int(r["distance_km"]),
        "eu": r["intra_eu"] == "yes", "pax": int(r["pax_total"]), "conn": int(r["pax_connecting"]),
        "missed": r["tobt_updated_on_time"] == "no", "turn": int(r["turnaround_delay_min"]),
        "code": r["iata_delay_code"], "cat": r["delay_category"], "exempt": r["extraordinary_exempt"] == "yes",
        "extra": int(r["extraordinary_min"]), "arr": int(r["arrival_delay_min"]),
    } for r in csv.DictReader(fh)]
keep = ("meta", "total_flights", "missed_tobt_updates", "mean_arrival_delay_min", "benchmark_check",
        "as_is", "scenarios", "monte_carlo")
data = {k: summary[k] for k in keep}
data["break_even"] = {"min_recovery_for_zero_exposure_min": summary["break_even"]["min_recovery_for_zero_exposure_min"]}
data["flights"] = flights
html = (BASE / "templates" / "dashboard.template.html").read_text(encoding="utf-8")
assert "/*__DATA__*/null" in html
out = html.replace("/*__DATA__*/null", json.dumps(data, separators=(",", ":")))
(BASE / "dashboard.html").write_text(out, encoding="utf-8")
print(f"dashboard.html written ({len(out):,} bytes, {len(flights)} flights embedded)")
