#!/usr/bin/env bash
# Rebuilds every output in dependency order. Python 3 standard library only.
set -euo pipefail
cd "$(dirname "$0")"
python3 analyze_emergency_routing.py    # model -> data/niederbayern_summary.json
python3 build_dashboard.py               # page  -> dashboard.html
python3 -m unittest discover -s tests    # checks
