#!/usr/bin/env python3
"""Builds dashboard.html from the model. Every number on the page is computed by Python, so page and docs cannot drift."""
import json
from pathlib import Path

import analyze_emergency_routing as m

BASE = Path(__file__).resolve().parent
cases = m.load()
grid = {f"{s}|{lf}|{tf}": m.simulate(cases, s, lf / 100, tf / 100)
        for s in m.STEPS for lf in (50, 100, 150) for tf in (0, 50, 100, 150)}
data = {"summary": m.analyze(cases), "cases": cases, "grid": grid, "hospitals": m.HOSPITALS + [m.KVB],
        "extra": m.EXTRA_TRANSPORT, "start": m.START_LOAD, "curve": m.WAIT_CURVE}
html = (BASE / "templates" / "dashboard.template.html").read_text(encoding="utf-8")
assert html.count("/*__DATA__*/null") == 1
(BASE / "dashboard.html").write_text(html.replace("/*__DATA__*/null", json.dumps(data, separators=(",", ":"), ensure_ascii=False)), encoding="utf-8")
print("dashboard.html written")
