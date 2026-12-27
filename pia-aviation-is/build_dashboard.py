#!/usr/bin/env python3
"""Generate dashboard.html: the template plus data/pia_summary.json, dq_findings.csv and parameters.csv inlined,
so nothing on the page is typed by hand."""
import csv
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
D = BASE / "data"
rd = lambda n: list(csv.DictReader((D / n).open(encoding="utf-8")))
payload = {
    "S": json.loads((D / "pia_summary.json").read_text()),
    "findings": rd("dq_findings.csv"),
    "ops": rd("operations_quarterly.csv"),
}
html = (BASE / "templates" / "dashboard.template.html").read_text()
html = html.replace("/*__DATA__*/", "window.PIA = " + json.dumps(payload, separators=(",", ":")) + ";")
(BASE / "dashboard.html").write_text(html, encoding="utf-8")
print(f"dashboard.html written ({len(html) // 1024} KB)")
