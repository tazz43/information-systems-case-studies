#!/usr/bin/env python3
"""Builds dashboard.html from the model. Every number on the page is computed by Python, so page and docs cannot drift."""
import json
from pathlib import Path

import analyze_bnpl as m

BASE = Path(__file__).resolve().parent
co = m.load()
grid = {}
for how in ("none", "policy", "best"):
    for auc in range(50, 96):
        p = {**m.BASE_P, "auc": auc / 100 if auc > 50 else 0.501}
        rows = []
        for c in co:
            x = 0.0 if how == "none" else m.policy_reject(c) if how == "policy" else m.best_reject(c, p)
            r = m.cohort(c, x, p, how != "none")
            rows.append([round(100 * x), round(r["loss"]), round(r["net"])])
        grid[f"{how}|{auc}"] = {"t": {k: round(v) for k, v in m.portfolio(co, how, p).items()}, "rows": rows}
data = {"summary": m.analyze(co), "cohorts": co, "grid": grid}
html = (BASE / "templates" / "dashboard.template.html").read_text(encoding="utf-8")
assert html.count("/*__DATA__*/null") == 1
(BASE / "dashboard.html").write_text(html.replace("/*__DATA__*/null", json.dumps(data, separators=(",", ":"))), encoding="utf-8")
print("dashboard.html written")
