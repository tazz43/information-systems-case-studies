#!/usr/bin/env python3
"""Builds dashboard.html from the model. Every number on the page is computed by Python, so page and docs cannot drift."""
import json
from pathlib import Path

import analyze_supply_chain as m

BASE = Path(__file__).resolve().parent
sup = m.load()
grid = {}
for shift in range(0, 101, 10):
    for verified in (0, 1):
        for decarb in (0, 50, 100):
            r = m.evaluate(sup, shift / 100, decarb / 100, bool(verified))
            grid[f"{shift}|{verified}|{decarb}"] = {
                "s3": round(r["scope3"]), "moved": round(r["moved_t"]), "cbam": [round(r["cbam"][y]) for y in m.YEARS]}
for s in sup:
    s["cost"] = [round(s["t"] * m.certificates_per_t(s["c0"], s["material"], y, s["verified"]) * m.PRICE) if s["cbam"] else 0
                 for y in m.YEARS]
data = {"summary": m.analyze(sup), "suppliers": sup, "grid": grid}
html = (BASE / "templates" / "dashboard.template.html").read_text(encoding="utf-8")
assert html.count("/*__DATA__*/null") == 1
(BASE / "dashboard.html").write_text(html.replace("/*__DATA__*/null", json.dumps(data, separators=(",", ":"))), encoding="utf-8")
print("dashboard.html written")
