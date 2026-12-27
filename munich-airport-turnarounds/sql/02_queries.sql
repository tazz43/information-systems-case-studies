-- 02_queries.sql  -  analysis queries (each block starts with "-- Qn:" and is run by build_db.py)

-- Q1: Scenario summary - exposure before/after, flights still liable, mean To-Be delay
SELECT scenario,
       SUM(asis_eur)                                   AS asis_eur,
       SUM(tobe_eur)                                   AS tobe_eur,
       SUM(asis_eur) - SUM(tobe_eur)                   AS saving_eur,
       SUM(tobe_eur > 0)                               AS flights_still_liable,
       ROUND(AVG(tobe_delay), 1)                       AS mean_tobe_delay_min
FROM v_exposure
GROUP BY scenario
ORDER BY AVG(recovery_min);

-- Q2: Who drives the exposure?  Ranked liable flights with running share (window functions)
WITH liable AS (
    SELECT flight_id, asis_eur FROM v_exposure WHERE scenario = 'base' AND asis_eur > 0
)
SELECT RANK() OVER (ORDER BY asis_eur DESC)                                   AS rnk,
       flight_id, asis_eur,
       ROUND(100.0 * SUM(asis_eur) OVER (ORDER BY asis_eur DESC, flight_id)
                   / SUM(asis_eur) OVER (), 1)                                AS cumulative_pct
FROM liable
ORDER BY rnk;

-- Q3: Does TOBT discipline matter?  Missed vs on-time TOBT
SELECT CASE t.tobt_updated_on_time WHEN 1 THEN 'TOBT on time' ELSE 'TOBT missed' END AS tobt_group,
       COUNT(*)                              AS flights,
       ROUND(AVG(t.turnaround_delay_min),1)  AS avg_turnaround_delay_min,
       ROUND(AVG(t.arrival_delay_min),1)     AS avg_arrival_delay_min,
       SUM(t.arrival_delay_min - d.extraordinary_min >= 180) AS flights_over_3h
FROM turnaround t JOIN delay_event d USING (flight_id)
GROUP BY t.tobt_updated_on_time
ORDER BY t.tobt_updated_on_time;

-- Q4: Root-cause Pareto with cumulative share of delay minutes
WITH by_code AS (
    SELECT c.code, c.category, COUNT(*) AS flights, SUM(t.turnaround_delay_min) AS delay_min
    FROM delay_event d
    JOIN delay_code c ON c.code = d.iata_code
    JOIN turnaround t USING (flight_id)
    WHERE c.code <> '0'
    GROUP BY c.code, c.category
)
SELECT code, category, flights, delay_min,
       ROUND(100.0 * SUM(delay_min) OVER (ORDER BY delay_min DESC, code) / SUM(delay_min) OVER (), 1) AS cumulative_pct
FROM by_code
ORDER BY delay_min DESC;

-- Q5: As-Is exposure by terminal
SELECT terminal, COUNT(*) AS flights, SUM(asis_eur > 0) AS liable_flights, SUM(asis_eur) AS asis_eur
FROM v_exposure WHERE scenario = 'base'
GROUP BY terminal ORDER BY asis_eur DESC;

-- Q6: Break-even - minutes each liable flight needs, and the recovery needed to clear the first k flights
SELECT flight_id, asis_delay, extraordinary_min,
       CAST(asis_delay - extraordinary_min - 179 AS INTEGER)  AS minutes_needed,
       MAX(CAST(asis_delay - extraordinary_min - 179 AS INTEGER))
           OVER (ORDER BY asis_delay - extraordinary_min, flight_id)   AS cumulative_recovery_needed,
       asis_eur
FROM v_exposure
WHERE scenario = 'base' AND asis_eur > 0
ORDER BY minutes_needed, flight_id;

-- Q7: Connecting passengers at risk (PROXY: arrival delay >= 45 min), As-Is vs base To-Be
SELECT terminal,
       SUM(CASE WHEN asis_delay  >= 45 THEN pax_connecting ELSE 0 END) AS conn_pax_at_risk_asis,
       SUM(CASE WHEN tobe_delay  >= 45 THEN pax_connecting ELSE 0 END) AS conn_pax_at_risk_tobe_base
FROM v_exposure WHERE scenario = 'base'
GROUP BY terminal ORDER BY conn_pax_at_risk_asis DESC;

-- Q8: Data-quality checks (every row should be 0 violations)
SELECT 'connecting pax > total pax'             AS check_name, COUNT(*) AS violations FROM flight WHERE pax_connecting > pax_total
UNION ALL SELECT 'flight without turnaround',   COUNT(*) FROM flight f LEFT JOIN turnaround t USING (flight_id) WHERE t.flight_id IS NULL
UNION ALL SELECT 'flight without delay event',  COUNT(*) FROM flight f LEFT JOIN delay_event d USING (flight_id) WHERE d.flight_id IS NULL
UNION ALL SELECT 'extraordinary minutes > arrival delay', COUNT(*) FROM delay_event d JOIN turnaround t USING (flight_id) WHERE d.extraordinary_min > t.arrival_delay_min
UNION ALL SELECT 'extraordinary code but 0 extraordinary minutes', COUNT(*) FROM delay_event d JOIN delay_code c ON c.code = d.iata_code WHERE c.default_extraordinary = 1 AND d.extraordinary_min = 0;
