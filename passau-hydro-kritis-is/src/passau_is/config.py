"""Configuration and reference dataset paths for Dreiflüsse-Leitstand."""

from pathlib import Path
import json
from typing import Any, Dict

PACKAGE_DIR = Path(__file__).resolve().parent
SRC_DIR = PACKAGE_DIR.parent
PROJECT_ROOT = SRC_DIR.parent
DATA_DIR = PROJECT_ROOT / "data"
WEB_DIR = PROJECT_ROOT / "web"
DB_PATH = DATA_DIR / "passau_leitstand.sqlite3"
REFERENCE_DATA_PATH = DATA_DIR / "passau_reference_data.json"
EVENT_LOG_PATH = DATA_DIR / "synthetic_ils_event_log.json"

PEGELONLINE_PASSAU_DONAU_UUID = "9f12c405-35ac-4d90-9b7b-023be355867e"
PEGELONLINE_MEASUREMENT_URL = (
    f"https://www.pegelonline.wsv.de/webservices/rest-v2/stations/"
    f"{PEGELONLINE_PASSAU_DONAU_UUID}/W/currentmeasurement.json"
)
PEGELONLINE_STATION_URL = (
    f"https://www.pegelonline.wsv.de/webservices/rest-v2/stations/"
    f"{PEGELONLINE_PASSAU_DONAU_UUID}.json"
)


def load_reference_data() -> Dict[str, Any]:
    """Load verified Passau gauge metadata, KRITIS nodes, and flood scenarios."""
    with REFERENCE_DATA_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def load_event_log_data() -> Dict[str, Any]:
    """Load calibrated synthetic ILS/SÄE crisis-response BPMN event logs."""
    with EVENT_LOG_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)
