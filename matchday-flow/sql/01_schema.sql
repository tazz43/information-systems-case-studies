-- 01_schema.sql - reporting layer over the simulation output (SQLite dialect)
PRAGMA foreign_keys = ON;

CREATE TABLE parameter (
    key      TEXT PRIMARY KEY,
    grp      TEXT NOT NULL CHECK (grp IN ('seats','gates','halftime')),
    label    TEXT NOT NULL,
    unit     TEXT NOT NULL,
    base     REAL NOT NULL,
    low      REAL NOT NULL,
    high     REAL NOT NULL CHECK (low <= base AND base <= high),
    status   TEXT NOT NULL CHECK (status IN ('SOURCED','ASSUMED')),
    source   TEXT NOT NULL
);

CREATE TABLE fixture (
    match_id    TEXT PRIMARY KEY,
    matchday    INTEGER NOT NULL,
    date_start  TEXT NOT NULL,
    date_end    TEXT NOT NULL,
    opponent    TEXT NOT NULL,
    day_type    TEXT NOT NULL CHECK (day_type IN ('fri_night','sat_evening','weekend','midweek')),
    kickoff     TEXT NOT NULL,
    demand_tier TEXT NOT NULL CHECK (demand_tier IN ('highest','high'))
);

CREATE TABLE scenario (
    name        TEXT PRIMARY KEY,
    description TEXT NOT NULL
);
INSERT INTO scenario VALUES
  ('asis',         'Today: existing exchange, nearest-gate entry, walk-up kiosks only'),
  ('conservative', 'All four levers at their low (cautious) values'),
  ('base',         'All four levers at their base values'),
  ('ambitious',    'All four levers at their high values');

CREATE TABLE match_result (
    scenario            TEXT NOT NULL REFERENCES scenario(name),
    match_id            TEXT NOT NULL REFERENCES fixture(match_id),
    no_shows            REAL NOT NULL,
    resold              REAL NOT NULL,
    empty               REAL NOT NULL CHECK (empty >= 0),
    attendance          REAL NOT NULL,
    fee_revenue         REAL NOT NULL,
    club_net_resale     REAL NOT NULL,
    gate_mean_wait      REAL NOT NULL,
    gate_p90_wait       REAL NOT NULL,
    late_fans           REAL NOT NULL,
    gate_fan_hours      REAL NOT NULL,
    ht_lost_share       REAL NOT NULL CHECK (ht_lost_share BETWEEN 0 AND 1),
    ht_wait_walk        REAL NOT NULL,
    ht_wait_all         REAL NOT NULL,
    ht_fan_hours        REAL NOT NULL,
    gross_concessions   REAL NOT NULL,
    club_net_concessions REAL NOT NULL,
    PRIMARY KEY (scenario, match_id)
);

-- Club value of a match = Zweitmarkt booking fees + club share of concession sales (system fee not counted).
CREATE VIEW v_match_value AS
SELECT scenario, match_id, fee_revenue + club_net_concessions AS club_value FROM match_result;

-- Each non-baseline scenario compared with As-Is, match by match.
CREATE VIEW v_delta AS
SELECT t.scenario, t.match_id,
       t.resold - a.resold                                         AS recovered_seats,
       t.fee_revenue - a.fee_revenue                               AS fee_uplift,
       t.gross_concessions - a.gross_concessions                   AS gross_concession_uplift,
       t.club_net_concessions - a.club_net_concessions             AS club_net_concession_uplift,
       (t.fee_revenue + t.club_net_concessions) - (a.fee_revenue + a.club_net_concessions) AS club_value,
       a.late_fans - t.late_fans                                   AS late_fans_avoided,
       (a.gate_fan_hours + a.ht_fan_hours) - (t.gate_fan_hours + t.ht_fan_hours) AS fan_hours_saved
FROM match_result t
JOIN match_result a ON a.match_id = t.match_id AND a.scenario = 'asis'
WHERE t.scenario <> 'asis';
