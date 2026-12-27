#!/usr/bin/env bash
# Rebuilds every output in dependency order. Standard-library Python 3 only.
set -euo pipefail
cd "$(dirname "$0")"
python3 analyze_turnarounds.py     # model  -> data/muc_summary.json
python3 build_db.py                # SQL    -> data/muc_acdm.db  (fails if SQL and Python disagree)
python3 build_dashboard.py         # page   -> dashboard.html
