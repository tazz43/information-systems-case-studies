#!/usr/bin/env python3
"""Launch the Dreiflüsse-Leitstand Web Cockpit and REST API."""

import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from passau_is.server import run_server  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Dreiflüsse-Leitstand Passau IS server.")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="Bind port (default: 8765)")
    args = parser.parse_args()
    run_server(host=args.host, port=args.port)


if __name__ == "__main__":
    main()
