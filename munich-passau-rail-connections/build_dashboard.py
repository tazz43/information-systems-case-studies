#!/usr/bin/env python3
"""Builds dashboard.html from the model. Every number on the page is computed by Python, so page and docs cannot drift."""
import json
from pathlib import Path

import analyze_rail_corridor as m

BASE = Path(__file__).resolve().parent
tr = m.load()
grid = {}
for rule in ("fixed", "dss"):
    for level in ("low", "base", "high"):
        for cap in range(0, m.MAX_HOLD + 1):
            grid[f"{rule}|{level}|{cap}"] = m.run(tr, rule, cap, m.ONBOARD[level])
summary = m.analyze(tr)
for t in tr:
    t["refund"] = round(t["pax"] * m.refund_per_pax(t["missed_delay"], t["fare"], t["fm"]))
    t["even"] = summary["break_even_onboard"].get(t["id"])
html = (BASE / "templates" / "dashboard.template.html").read_text(encoding="utf-8")
assert html.count("/*__DATA__*/null") == 1
data = {"summary": summary, "trains": tr, "grid": grid}
(BASE / "dashboard.html").write_text(html.replace("/*__DATA__*/null", json.dumps(data, separators=(",", ":"), ensure_ascii=False)), encoding="utf-8")
print("dashboard.html written")
