#!/usr/bin/env python3
"""CLI utility to query the official PEGELONLINE WSV REST API for PASSAU DONAU."""

import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from passau_is.hydrology import fetch_live_pegelonline  # noqa: E402


def main() -> None:
    result = fetch_live_pegelonline()
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
