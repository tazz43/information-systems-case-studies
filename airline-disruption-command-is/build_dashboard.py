#!/usr/bin/env python3
"""Builds dashboard.html from the model's data. The page repeats the model in JavaScript and checks itself against Python's results."""
import json

import occ_engine as m

con = m.build_db()
tails, conns = m.load(con)
con.close()
summary = json.loads(m.OUT_JSON.read_text(encoding="utf-8"))
expected = {s: {"means": {k: v["mean"] for k, v in r["results"].items()}, "plan": r["plan"]} for s, r in summary["severity"].items()}
data = {"params": m.PARAMS, "rules": m.RULES, "tails": tails, "conns": conns, "expected": expected}
html = (m.BASE / "templates" / "dashboard.template.html").read_text(encoding="utf-8")
assert html.count("/*__DATA__*/null") == 1
(m.BASE / "dashboard.html").write_text(html.replace("/*__DATA__*/null", json.dumps(data, separators=(",", ":"), ensure_ascii=False)), encoding="utf-8")
print("dashboard.html written")
