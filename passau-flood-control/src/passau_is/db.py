"""SQLite relational persistence layer for Dreiflüsse-Leitstand."""

from pathlib import Path
import json
import sqlite3
from typing import Any, Dict, List, Optional

from .config import DB_PATH, load_event_log_data, load_reference_data


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS gauges (
    gauge_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    river TEXT NOT NULL,
    wsv_number TEXT,
    wsv_uuid TEXT,
    river_km REAL,
    lat REAL NOT NULL,
    lon REAL NOT NULL,
    mnw_cm INTEGER NOT NULL,
    mw_cm INTEGER NOT NULL,
    mhw_cm INTEGER NOT NULL,
    ms1_cm INTEGER NOT NULL,
    ms2_cm INTEGER NOT NULL,
    ms3_cm INTEGER NOT NULL,
    ms4_cm INTEGER NOT NULL,
    hsw_cm INTEGER
);

CREATE TABLE IF NOT EXISTS official_impact_marks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    gauge_id TEXT NOT NULL,
    threshold_cm INTEGER NOT NULL,
    code TEXT NOT NULL,
    label TEXT NOT NULL,
    severity TEXT NOT NULL,
    affected_zone TEXT NOT NULL,
    FOREIGN KEY (gauge_id) REFERENCES gauges(gauge_id)
);

CREATE TABLE IF NOT EXISTS kritis_assets (
    asset_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    sector TEXT NOT NULL,
    kritis_tier TEXT NOT NULL,
    river_ref TEXT NOT NULL,
    lat REAL NOT NULL,
    lon REAL NOT NULL,
    warn_cm INTEGER NOT NULL,
    critical_cm INTEGER NOT NULL,
    fail_cm INTEGER NOT NULL,
    population_exposed INTEGER NOT NULL,
    protectable INTEGER NOT NULL,
    barrier_need_m INTEGER NOT NULL,
    pump_need INTEGER NOT NULL,
    sandbag_need INTEGER NOT NULL,
    crew_need INTEGER NOT NULL,
    FOREIGN KEY (river_ref) REFERENCES gauges(gauge_id)
);

CREATE TABLE IF NOT EXISTS kritis_dependencies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id TEXT NOT NULL,
    target_id TEXT NOT NULL,
    relation TEXT NOT NULL,
    weight REAL NOT NULL,
    FOREIGN KEY (source_id) REFERENCES kritis_assets(asset_id),
    FOREIGN KEY (target_id) REFERENCES kritis_assets(asset_id)
);

CREATE TABLE IF NOT EXISTS scenarios (
    scenario_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT NOT NULL,
    is_historical_benchmark INTEGER NOT NULL,
    donau_cm INTEGER NOT NULL,
    inn_cm INTEGER NOT NULL,
    ilz_cm INTEGER NOT NULL,
    timeline_json TEXT NOT NULL,
    donau_series_json TEXT NOT NULL,
    inn_series_json TEXT NOT NULL,
    ilz_series_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS crisis_cases (
    case_id TEXT PRIMARY KEY,
    campaign TEXT NOT NULL,
    meldestufe INTEGER NOT NULL,
    peak_donau_cm INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS event_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL,
    seq_no INTEGER NOT NULL,
    activity TEXT NOT NULL,
    offset_min INTEGER NOT NULL,
    resource TEXT NOT NULL,
    sector TEXT NOT NULL,
    FOREIGN KEY (case_id) REFERENCES crisis_cases(case_id)
);

CREATE TABLE IF NOT EXISTS audit_runs (
    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    mode TEXT NOT NULL,
    donau_cm INTEGER NOT NULL,
    inn_cm INTEGER NOT NULL,
    ilz_cm INTEGER NOT NULL,
    effective_donau_cm INTEGER NOT NULL,
    overall_alert_level INTEGER NOT NULL,
    mean_kritis_risk REAL NOT NULL,
    notes TEXT
);
"""


def get_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    """Open a SQLite connection with row dictionary access enabled."""
    target = db_path or DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: Optional[Path] = None, force_reseed: bool = False) -> Path:
    """Create schema and seed reference data and event logs idempotently."""
    target = db_path or DB_PATH
    conn = get_connection(target)
    try:
        conn.executescript(SCHEMA_SQL)
        existing_gauges = conn.execute("SELECT COUNT(*) FROM gauges").fetchone()[0]
        if force_reseed or existing_gauges == 0:
            _seed_database(conn)
        conn.commit()
    finally:
        conn.close()
    return target


def _seed_database(conn: sqlite3.Connection) -> None:
    """Populate SQLite tables from verified JSON reference and event log files."""
    for table in (
        "event_log",
        "crisis_cases",
        "scenarios",
        "kritis_dependencies",
        "kritis_assets",
        "official_impact_marks",
        "gauges",
    ):
        conn.execute(f"DELETE FROM {table}")

    ref = load_reference_data()
    for g in ref["gauges"]:
        conn.execute(
            """
            INSERT INTO gauges (
                gauge_id, name, river, wsv_number, wsv_uuid, river_km,
                lat, lon, mnw_cm, mw_cm, mhw_cm, ms1_cm, ms2_cm, ms3_cm, ms4_cm, hsw_cm
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                g["gauge_id"],
                g["name"],
                g["river"],
                g["wsv_number"],
                g["wsv_uuid"],
                g["river_km"],
                g["lat"],
                g["lon"],
                g["mnw_cm"],
                g["mw_cm"],
                g["mhw_cm"],
                g["ms1_cm"],
                g["ms2_cm"],
                g["ms3_cm"],
                g["ms4_cm"],
                g["hsw_cm"],
            ),
        )

    for m in ref["official_impact_marks"]:
        conn.execute(
            """
            INSERT INTO official_impact_marks (
                gauge_id, threshold_cm, code, label, severity, affected_zone
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                m["gauge_id"],
                m["threshold_cm"],
                m["code"],
                m["label"],
                m["severity"],
                m["affected_zone"],
            ),
        )

    for a in ref["kritis_assets"]:
        conn.execute(
            """
            INSERT INTO kritis_assets (
                asset_id, name, sector, kritis_tier, river_ref, lat, lon,
                warn_cm, critical_cm, fail_cm, population_exposed, protectable,
                barrier_need_m, pump_need, sandbag_need, crew_need
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                a["asset_id"],
                a["name"],
                a["sector"],
                a["kritis_tier"],
                a["river_ref"],
                a["lat"],
                a["lon"],
                a["warn_cm"],
                a["critical_cm"],
                a["fail_cm"],
                a["population_exposed"],
                1 if a["protectable"] else 0,
                a["barrier_need_m"],
                a["pump_need"],
                a["sandbag_need"],
                a["crew_need"],
            ),
        )

    for dep in ref["kritis_dependencies"]:
        conn.execute(
            """
            INSERT INTO kritis_dependencies (source_id, target_id, relation, weight)
            VALUES (?, ?, ?, ?)
            """,
            (dep["source"], dep["target"], dep["relation"], dep["weight"]),
        )

    for s in ref["scenarios"]:
        conn.execute(
            """
            INSERT INTO scenarios (
                scenario_id, name, description, is_historical_benchmark,
                donau_cm, inn_cm, ilz_cm, timeline_json,
                donau_series_json, inn_series_json, ilz_series_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                s["scenario_id"],
                s["name"],
                s["description"],
                1 if s["is_historical_benchmark"] else 0,
                s["donau_cm"],
                s["inn_cm"],
                s["ilz_cm"],
                json.dumps(s["timeline_hours"]),
                json.dumps(s["donau_series_cm"]),
                json.dumps(s["inn_series_cm"]),
                json.dumps(s["ilz_series_cm"]),
            ),
        )

    logs = load_event_log_data()
    for case in logs["cases"]:
        conn.execute(
            """
            INSERT INTO crisis_cases (case_id, campaign, meldestufe, peak_donau_cm)
            VALUES (?, ?, ?, ?)
            """,
            (case["case_id"], case["campaign"], case["meldestufe"], case["peak_donau_cm"]),
        )
        for idx, ev in enumerate(case["events"], start=1):
            conn.execute(
                """
                INSERT INTO event_log (case_id, seq_no, activity, offset_min, resource, sector)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    case["case_id"],
                    idx,
                    ev["activity"],
                    ev["offset_min"],
                    ev["resource"],
                    ev["sector"],
                ),
            )


def record_audit_run(
    mode: str,
    donau_cm: int,
    inn_cm: int,
    ilz_cm: int,
    effective_donau_cm: int,
    overall_alert_level: int,
    mean_kritis_risk: float,
    notes: str = "",
    db_path: Optional[Path] = None,
) -> None:
    """Log each simulation or optimization snapshot into the SQLite audit trail."""
    conn = get_connection(db_path)
    try:
        conn.execute(
            """
            INSERT INTO audit_runs (
                mode, donau_cm, inn_cm, ilz_cm, effective_donau_cm,
                overall_alert_level, mean_kritis_risk, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                mode,
                donau_cm,
                inn_cm,
                ilz_cm,
                effective_donau_cm,
                overall_alert_level,
                round(mean_kritis_risk, 4),
                notes,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def fetch_recent_audit_runs(limit: int = 10, db_path: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Return recent simulation audit records."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT run_id, created_at, mode, donau_cm, inn_cm, ilz_cm,
                   effective_donau_cm, overall_alert_level, mean_kritis_risk, notes
            FROM audit_runs
            ORDER BY run_id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
