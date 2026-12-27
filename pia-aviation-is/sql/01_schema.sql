-- PIA turnaround information system: relational schema (SQLite)
-- Canonical key: aircraft.aircraft_id (PA-nnn). Source ids (PK-nnn, PIA-nnn, 'PA-003-') are normalised on load.
PRAGMA foreign_keys = ON;

CREATE TABLE aircraft (
  aircraft_id        TEXT PRIMARY KEY,
  aircraft_type      TEXT NOT NULL CHECK (aircraft_type IN ('A320-200','B777-200ER','ATR42-500')),
  operational_status TEXT NOT NULL CHECK (operational_status IN ('Operational','Grounded')),
  grounding_reason   TEXT,
  total_hours_flown  INTEGER,
  route_category     TEXT
);

-- one row per source row; end_date_exclusive is the first day back in service (as-of date + 1 when still open)
CREATE TABLE grounding (
  row_no             INTEGER PRIMARY KEY,
  aircraft_id        TEXT NOT NULL REFERENCES aircraft(aircraft_id),
  grounding_reason   TEXT NOT NULL,
  physical           INTEGER NOT NULL CHECK (physical IN (0,1)),   -- 0 = regulatory route ban, not a grounded aircraft
  start_date         TEXT NOT NULL,
  end_date_exclusive TEXT NOT NULL,
  censored           INTEGER NOT NULL,
  dropped            TEXT,                                          -- 'duplicate-episode' rows are excluded from totals
  repaired           TEXT,
  cost_pkr_m         INTEGER NOT NULL
);

CREATE TABLE maintenance (
  event_id        INTEGER PRIMARY KEY,
  aircraft_id     TEXT NOT NULL REFERENCES aircraft(aircraft_id),
  check_type      TEXT NOT NULL CHECK (check_type IN ('A','B','C')),
  scheduled_date  TEXT NOT NULL,
  logged_date     TEXT NOT NULL,
  duration_days   INTEGER NOT NULL,
  cost_pkr_m      REAL NOT NULL
);

CREATE TABLE delay (
  flight_no       TEXT, aircraft_type TEXT, event_date TEXT, route TEXT,
  status          TEXT CHECK (status IN ('Delayed','Cancelled')),
  delay_type      TEXT,
  duration_hours  REAL,                 -- NULL when the source cell is blank
  cost_pkr_m      REAL,                 -- NULL when the source cell is blank
  delay_reason    TEXT
);

CREATE TABLE ops_quarter (
  quarter TEXT PRIMARY KEY, qstart TEXT NOT NULL, qend TEXT NOT NULL,
  flights_operated INTEGER, domestic_flights INTEGER, international_flights INTEGER,
  load_factor_pct REAL, on_time_pct REAL, cancellations INTEGER, avg_turnaround_min REAL,
  rpk_millions REAL, ask_millions REAL, delay_hours REAL, complaints_per_1000_pax REAL
);

CREATE TABLE finance_year (
  year INTEGER PRIMARY KEY, total_revenue_pkr_b REAL, passenger_revenue_pkr_b REAL, cargo_revenue_pkr_b REAL,
  fuel_cost_pkr_b REAL, maintenance_cost_pkr_b REAL, labour_cost_pkr_b REAL, other_op_cost_pkr_b REAL,
  finance_cost_pkr_b REAL, reported_net_profit_pkr_b REAL, underlying_net_profit_pkr_b REAL, debt_outstanding_pkr_b REAL
);

CREATE TABLE parameter (
  name TEXT PRIMARY KEY, description TEXT, unit TEXT, low REAL, base REAL, high REAL,
  status TEXT CHECK (status IN ('SOURCED','ASSUMED')), source_id TEXT
);

CREATE TABLE finding (
  finding_id TEXT PRIMARY KEY, rule_id TEXT, severity TEXT, table_name TEXT, record TEXT,
  issue TEXT, evidence TEXT, treatment TEXT
);

-- aircraft-days grounded per year, physical groundings only, duplicates excluded
CREATE VIEW v_grounded_days_year AS
SELECT y.year,
       CAST(SUM(MAX(0, julianday(MIN(g.end_date_exclusive, y.ystart_next)) - julianday(MAX(g.start_date, y.ystart)))) AS INTEGER) AS physical_days,
       CAST(SUM(CASE WHEN g.grounding_reason IN ('Technical Issue','Spare Parts Shortage')
            THEN MAX(0, julianday(MIN(g.end_date_exclusive, y.ystart_next)) - julianday(MAX(g.start_date, y.ystart))) ELSE 0 END) AS INTEGER) AS technical_parts_days,
       CAST(julianday(y.ystart_next) - julianday(y.ystart) AS INTEGER) AS calendar_days
FROM (SELECT 2022 AS year, '2022-01-01' AS ystart, '2023-01-01' AS ystart_next UNION ALL
      SELECT 2023, '2023-01-01', '2024-01-01' UNION ALL SELECT 2024, '2024-01-01', '2025-01-01') y
CROSS JOIN grounding g
WHERE g.physical = 1 AND g.dropped = ''
GROUP BY y.year;
