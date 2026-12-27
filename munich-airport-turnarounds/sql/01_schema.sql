-- 01_schema.sql  -  relational model for the MUC A-CDM / EU 261 case (SQLite dialect)
-- Mirrors the ER diagram in docs/02.  Boolean columns are 0/1 integers.

PRAGMA foreign_keys = ON;

CREATE TABLE airport (
    iata    TEXT PRIMARY KEY,
    name    TEXT NOT NULL,
    lat     REAL NOT NULL,
    lon     REAL NOT NULL,
    in_eu   INTEGER NOT NULL CHECK (in_eu IN (0,1))
);

CREATE TABLE stand (
    stand_id  INTEGER PRIMARY KEY,
    terminal  TEXT NOT NULL CHECK (terminal IN ('T1','T2','T2S'))
);

-- IATA AHM 730 delay codes used in the case (0 = no delay cause).
CREATE TABLE delay_code (
    code                    TEXT PRIMARY KEY,
    category                TEXT NOT NULL,
    default_extraordinary   INTEGER NOT NULL CHECK (default_extraordinary IN (0,1))
);

CREATE TABLE flight (
    flight_id       TEXT PRIMARY KEY,
    dest_iata       TEXT NOT NULL REFERENCES airport(iata),
    distance_km     INTEGER NOT NULL CHECK (distance_km > 0),
    intra_eu        INTEGER NOT NULL CHECK (intra_eu IN (0,1)),
    stand_id        INTEGER NOT NULL REFERENCES stand(stand_id),
    pax_total       INTEGER NOT NULL CHECK (pax_total > 0),
    pax_connecting  INTEGER NOT NULL CHECK (pax_connecting >= 0 AND pax_connecting <= pax_total)
);

-- One turnaround per flight in this dataset (1:1).  tobt_updated_on_time is a BINARY SIMPLIFICATION of
-- Munich's scored TOBT timeliness KPI (see docs/05).
CREATE TABLE turnaround (
    flight_id             TEXT PRIMARY KEY REFERENCES flight(flight_id),
    inbound_delay_min     INTEGER NOT NULL,
    tobt_updated_on_time  INTEGER NOT NULL CHECK (tobt_updated_on_time IN (0,1)),
    turnaround_delay_min  INTEGER NOT NULL CHECK (turnaround_delay_min >= 0),
    arrival_delay_min     INTEGER NOT NULL CHECK (arrival_delay_min >= 0)
);

-- Root cause.  extraordinary_min = minutes of the arrival delay due to an extraordinary circumstance
-- (subtracted before the 3-hour test, CJEU C-315/15).
CREATE TABLE delay_event (
    flight_id          TEXT PRIMARY KEY REFERENCES flight(flight_id),
    iata_code          TEXT NOT NULL REFERENCES delay_code(code),
    extraordinary_min  INTEGER NOT NULL CHECK (extraordinary_min >= 0)
);

-- A-CDM benefit assumptions: recovery R = penalty_min * fraction, applied to missed-TOBT flights only.
CREATE TABLE scenario (
    name         TEXT PRIMARY KEY,
    penalty_min  REAL NOT NULL,
    fraction     REAL NOT NULL CHECK (fraction BETWEEN 0 AND 1)
);

INSERT INTO delay_code VALUES
    ('0','On-Time',0), ('11','Passenger/Check-in',0), ('31','Loadsheet/Docs Late',0),
    ('32','Ramp Loading/Baggage',0), ('41','Aircraft Technical Defect',0),
    ('81','ATFM En-Route Capacity',1), ('89','Airport/ATC Pushback',1);

INSERT INTO scenario VALUES ('conservative',15,0.50), ('base',20,0.75), ('optimistic',25,1.00);

-- Per flight x scenario: the A-CDM recovery (missed-TOBT flights only, never more than the controllable delay).
CREATE VIEW v_flight_scenario AS
SELECT s.name AS scenario, f.flight_id, f.pax_total, f.pax_connecting,
       st.terminal,
       CASE WHEN f.distance_km <= 1500 THEN 250
            WHEN f.intra_eu = 1 OR f.distance_km <= 3500 THEN 400
            ELSE 600 END                                         AS tier_eur,
       t.arrival_delay_min                                       AS asis_delay,
       d.extraordinary_min,
       CASE WHEN t.tobt_updated_on_time = 0
            THEN MIN(s.penalty_min * s.fraction, MAX(0, t.arrival_delay_min - d.extraordinary_min))
            ELSE 0 END                                           AS recovery_min
FROM scenario s
CROSS JOIN flight f
JOIN turnaround t USING (flight_id)
JOIN delay_event d USING (flight_id)
JOIN stand st ON st.stand_id = f.stand_id;

-- Adds the To-Be delay and the statutory exposure before/after (3 h test AFTER subtracting extraordinary minutes).
CREATE VIEW v_exposure AS
SELECT *,
       MAX(0, asis_delay - recovery_min) AS tobe_delay,
       CASE WHEN asis_delay - extraordinary_min >= 180 THEN pax_total * tier_eur ELSE 0 END                    AS asis_eur,
       CASE WHEN (asis_delay - recovery_min) - extraordinary_min >= 180 THEN pax_total * tier_eur ELSE 0 END   AS tobe_eur
FROM v_flight_scenario;
