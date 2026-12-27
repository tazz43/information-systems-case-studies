"""Hydrological risk fusion, HND Meldestufe classification, and live PEGELONLINE adapter."""

from pathlib import Path
import json
from typing import Any, Dict, List, Optional
from urllib.error import URLError
from urllib.request import Request, urlopen

from .config import PEGELONLINE_MEASUREMENT_URL, PEGELONLINE_PASSAU_DONAU_UUID
from .db import get_connection


def classify_meldestufe(level_cm: float, gauge_row: Dict[str, Any]) -> int:
    """Classify water level in cm into official Bavarian HND Meldestufen (0 to 4)."""
    if level_cm >= gauge_row["ms4_cm"]:
        return 4
    if level_cm >= gauge_row["ms3_cm"]:
        return 3
    if level_cm >= gauge_row["ms2_cm"]:
        return 2
    if level_cm >= gauge_row["ms1_cm"]:
        return 1
    return 0


def meldestufe_label(ms: int) -> str:
    """Return human-readable Bavarian HND alert designation."""
    labels = {
        0: "Normalbetrieb (Unterhalb Meldebeginn)",
        1: "Meldestufe 1 (Meldebeginn / Kleine Ausuferungen)",
        2: "Meldestufe 2 (Überflutete Flächen / Verkehrsbehinderungen)",
        3: "Meldestufe 3 (Grundstücke/Keller überflutet / Sperrungen)",
        4: "Meldestufe 4 (Großflächige Bebauung betroffen / Katastrophenfall-Schwelle)",
    }
    return labels.get(ms, "Unbekannt")


def compute_confluence_backwater(donau_cm: int, inn_cm: int, ilz_cm: int) -> Dict[str, Any]:
    """
    Confluence stress allowance for the asset-risk model (an ASSUMPTION, not hydraulics).

    Adds a margin to the Donau level when Inn and Ilz are high at the same time. The real gauge
    already contains any backwater present at the gauge, so this may double count and is deliberately
    conservative. It must never be used for official alert levels, flood marks or the shipping limit.
    """
    inn_excess = max(0.0, (inn_cm - 540) / 210.0)
    ilz_excess = max(0.0, (ilz_cm - 280) / 100.0)
    donau_factor = min(1.0, max(0.0, (donau_cm - 600) / 250.0))

    inn_boost = round(28.0 * min(1.35, inn_excess) * (0.4 + 0.6 * donau_factor))
    ilz_boost = round(10.0 * min(1.25, ilz_excess) * (0.4 + 0.6 * donau_factor))
    total_boost = inn_boost + ilz_boost
    effective_donau_cm = donau_cm + total_boost

    return {
        "raw_donau_cm": donau_cm,
        "inn_backwater_boost_cm": inn_boost,
        "ilz_backwater_boost_cm": ilz_boost,
        "total_backwater_boost_cm": total_boost,
        "effective_donau_cm": effective_donau_cm,
    }


def evaluate_hydrology(
    donau_cm: int,
    inn_cm: int,
    ilz_cm: int,
    db_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Evaluate all Passau gauges, active HND impact marks, and confluence state."""
    conn = get_connection(db_path)
    try:
        gauge_rows = {
            row["gauge_id"]: dict(row)
            for row in conn.execute("SELECT * FROM gauges").fetchall()
        }
        marks = [
            dict(row)
            for row in conn.execute(
                "SELECT * FROM official_impact_marks ORDER BY threshold_cm ASC"
            ).fetchall()
        ]
    finally:
        conn.close()

    confluence = compute_confluence_backwater(donau_cm, inn_cm, ilz_cm)
    effective_donau_cm = confluence["effective_donau_cm"]

    levels = {
        "PASSAU_DONAU": donau_cm,
        "PASSAU_INN": inn_cm,
        "KALTENECK_ILZ": ilz_cm,
    }

    gauge_states: List[Dict[str, Any]] = []
    max_ms = 0
    for gid, g in gauge_rows.items():
        raw_val = levels[gid]
        eff_val = effective_donau_cm if gid == "PASSAU_DONAU" else raw_val
        ms_raw = classify_meldestufe(raw_val, g)
        ms_eff = classify_meldestufe(eff_val, g)
        # Official alert levels are defined on the measured gauge reading only
        max_ms = max(max_ms, ms_raw)
        deviation_mw = raw_val - g["mw_cm"]
        gauge_states.append(
            {
                "gauge_id": gid,
                "name": g["name"],
                "river": g["river"],
                "wsv_number": g["wsv_number"],
                "wsv_uuid": g["wsv_uuid"],
                "river_km": g["river_km"],
                "current_cm": raw_val,
                "effective_cm": eff_val,
                "mw_cm": g["mw_cm"],
                "deviation_mw_cm": deviation_mw,
                "meldestufe": ms_raw,
                "effective_meldestufe": ms_eff,
                "meldestufe_label": meldestufe_label(ms_raw),
                "thresholds": {
                    "ms1": g["ms1_cm"],
                    "ms2": g["ms2_cm"],
                    "ms3": g["ms3_cm"],
                    "ms4": g["ms4_cm"],
                    "hsw": g["hsw_cm"],
                },
            }
        )

    triggered_marks = [
        m for m in marks if m["gauge_id"] == "PASSAU_DONAU" and donau_cm >= m["threshold_cm"]
    ]
    next_marks = [
        m for m in marks if m["gauge_id"] == "PASSAU_DONAU" and donau_cm < m["threshold_cm"]
    ]

    hsw_exceeded = donau_cm >= (gauge_rows["PASSAU_DONAU"]["hsw_cm"] or 780)
    katastrophenfall_advised = max_ms >= 4

    return {
        "gauges": gauge_states,
        "confluence": confluence,
        "overall_meldestufe": max_ms,
        "overall_status_label": meldestufe_label(max_ms),
        "hsw_shipping_suspended": hsw_exceeded,
        "katastrophenfall_advised": katastrophenfall_advised,
        "triggered_marks": triggered_marks,
        "next_threshold": next_marks[0] if next_marks else None,
    }


def fetch_live_pegelonline(timeout_sec: float = 4.0) -> Dict[str, Any]:
    """
    Fetch live water level measurement for PASSAU DONAU from PEGELONLINE (WSV REST API).
    Returns a structured dict indicating success or graceful fallback when offline.
    """
    req = Request(
        PEGELONLINE_MEASUREMENT_URL,
        headers={"Accept": "application/json", "User-Agent": "Passau-Hydro-KRITIS-IS/1.0"},
    )
    try:
        with urlopen(req, timeout=timeout_sec) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        value_cm = int(round(float(payload["value"])))
        return {
            "online": True,
            "source": "PEGELONLINE WSV REST API v2",
            "station_uuid": PEGELONLINE_PASSAU_DONAU_UUID,
            "station_name": "PASSAU DONAU",
            "donau_cm": value_cm,
            "timestamp": payload.get("timestamp"),
            "trend": payload.get("trend"),
            "state_mnw_mhw": payload.get("stateMnwMhw"),
            "state_nsw_hsw": payload.get("stateNswHsw"),
        }
    except (URLError, TimeoutError, ValueError, KeyError, OSError) as exc:
        return {
            "online": False,
            "source": "PEGELONLINE WSV REST API v2 (Offline / Sandboxed Fallback)",
            "station_uuid": PEGELONLINE_PASSAU_DONAU_UUID,
            "station_name": "PASSAU DONAU",
            "error": str(exc),
        }
