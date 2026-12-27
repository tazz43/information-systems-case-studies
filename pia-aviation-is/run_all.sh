#!/usr/bin/env bash
# Rebuild everything. Any failed cross-check stops the run.
set -euo pipefail
cd "$(dirname "$0")"
python3 -I analyze_pia_is.py
python3 -I build_db.py
python3 -I build_dashboard.py
