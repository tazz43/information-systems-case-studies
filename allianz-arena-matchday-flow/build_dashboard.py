#!/usr/bin/env python3
"""Builds the standalone dashboard.html (data + JS port of the model embedded) from the CSVs and data/summary.json.
Run after matchday_model.py:   python3 build_dashboard.py"""
import json
from pathlib import Path

import importlib.util

BASE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("matchday_model", BASE / "matchday_model.py")
mm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mm)

S = json.loads((BASE / "data" / "summary.json").read_text(encoding="utf-8"))
reg = mm.load_register()
data = {
    "register": reg,
    "fixtures": mm.load_fixtures(),
    "monte_carlo": S["monte_carlo"],
    "tornado": S["tornado"],
    "levers": S["levers"],
    "curves": {"equivalence": S["curves"]["equivalence"]},
    "des": S["des_validation"],
}
html = (BASE / "templates" / "dashboard.template.html").read_text(encoding="utf-8")
assert "/*__DATA__*/null" in html
out = html.replace("/*__DATA__*/null", json.dumps(data, separators=(",", ":")))
(BASE / "dashboard.html").write_text(out, encoding="utf-8")
print(f"dashboard.html written ({len(out):,} bytes)")
