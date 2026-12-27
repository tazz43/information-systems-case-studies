#!/usr/bin/env python3
"""Reproducible CLI pipeline: seed SQLite, evaluate scenario, optimize dispatch, export Lagebericht."""

import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from passau_is.db import init_db  # noqa: E402
from passau_is.reporting import build_executive_briefing  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Dreiflüsse-Leitstand batch analysis pipeline.")
    parser.add_argument("--donau", type=int, default=998, help="Passau/Donau level in cm (default: 998)")
    parser.add_argument("--inn", type=int, default=700, help="Passau Marienbrücke/Inn level in cm (default: 700)")
    parser.add_argument("--ilz", type=int, default=335, help="Kalteneck/Ilz level in cm (default: 335)")
    parser.add_argument(
        "--out",
        default=str(PROJECT_ROOT / "data" / "latest_lagebericht.md"),
        help="Output Markdown briefing path",
    )
    args = parser.parse_args()

    init_db(force_reseed=True)
    briefing = build_executive_briefing(args.donau, args.inn, args.ilz)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(briefing["markdown"], encoding="utf-8")

    print(briefing["markdown"])
    print(f"\nSaved Lagebericht to: {out_path}")


if __name__ == "__main__":
    main()
