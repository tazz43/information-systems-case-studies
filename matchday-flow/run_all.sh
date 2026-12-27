#!/usr/bin/env bash
# Rebuilds every output in dependency order. Python 3 standard library only.
set -euo pipefail
cd "$(dirname "$0")"
python3 matchday_model.py      # model     -> data/summary.json, data/match_results.csv
python3 build_db.py            # SQL layer -> data/matchday.db (fails if SQL and Python disagree)
python3 build_dashboard.py     # page      -> dashboard.html
