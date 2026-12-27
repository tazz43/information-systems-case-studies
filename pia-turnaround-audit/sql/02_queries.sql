-- Q1  availability by year (physical groundings; 34-tail fleet)
-- name: q1_availability
SELECT year, physical_days, technical_parts_days, calendar_days,
       ROUND(100.0 * (1 - physical_days / (34.0 * calendar_days)), 1) AS availability_pct
FROM v_grounded_days_year ORDER BY year;

-- Q2  average aircraft grounded per quarter vs cancellation rate (input to the rank-correlation test)
-- name: q2_grounded_vs_cancel
SELECT o.quarter,
       ROUND(SUM(MAX(0, julianday(MIN(g.end_date_exclusive, o.qend)) - julianday(MAX(g.start_date, o.qstart)))) /
             (julianday(o.qend) - julianday(o.qstart)), 2) AS avg_grounded,
       ROUND(100.0 * o.cancellations / o.flights_operated, 1) AS cancel_rate_pct
FROM ops_quarter o CROSS JOIN grounding g
WHERE g.physical = 1 AND g.dropped = ''
GROUP BY o.quarter ORDER BY o.quarter;

-- Q3  maintenance by check type: events, mean duration, total cost
-- name: q3_maintenance
SELECT check_type, COUNT(*) AS events, ROUND(AVG(duration_days), 1) AS mean_days, ROUND(SUM(cost_pkr_m), 1) AS cost_pkr_m
FROM maintenance GROUP BY check_type ORDER BY check_type;

-- Q4  coverage: tails with no maintenance record in three years
-- name: q4_no_maintenance
SELECT a.aircraft_id, a.aircraft_type, a.operational_status
FROM aircraft a LEFT JOIN maintenance m ON m.aircraft_id = a.aircraft_id
WHERE m.event_id IS NULL ORDER BY a.aircraft_id;

-- Q5  registry vs grounding log: tails the log holds open but the registry calls Operational
-- name: q5_status_conflict
SELECT g.aircraft_id, g.grounding_reason, g.start_date
FROM grounding g JOIN aircraft a ON a.aircraft_id = g.aircraft_id
WHERE g.censored = 1 AND g.dropped = '' AND a.operational_status = 'Operational'
ORDER BY g.aircraft_id;

-- Q6  delay Pareto: blanks are NULL, so means ignore them
-- name: q6_delay_pareto
SELECT delay_type, COUNT(*) AS events, ROUND(SUM(duration_hours), 1) AS hours, ROUND(SUM(cost_pkr_m), 2) AS cost_pkr_m,
       SUM(cost_pkr_m IS NULL) AS cost_blank
FROM delay GROUP BY delay_type ORDER BY events DESC;

-- Q7  does the P&L foot?  revenue - listed cost lines vs reported net
-- name: q7_footing
SELECT year, ROUND(total_revenue_pkr_b - (fuel_cost_pkr_b + maintenance_cost_pkr_b + labour_cost_pkr_b + other_op_cost_pkr_b + finance_cost_pkr_b), 1) AS implied_net,
       reported_net_profit_pkr_b AS reported_net
FROM finance_year ORDER BY year;

-- Q8  2026 base case recomputed in SQL from parameter.base and derived constants (lease 5, MRO cut 30%)
-- name: q8_model_base
WITH p AS (SELECT name, base FROM parameter),
 k AS (
  SELECT (SELECT total_revenue_pkr_b * 1000.0 FROM finance_year WHERE year = 2024) /
         (34 * (SELECT calendar_days FROM v_grounded_days_year WHERE year = 2024) - (SELECT physical_days FROM v_grounded_days_year WHERE year = 2024)) AS rev_day,
         (SELECT SUM(duration_days) / 3.0 FROM maintenance WHERE check_type = 'C') AS c_days,
         (SELECT AVG(technical_parts_days) FROM v_grounded_days_year) AS addr_days
 )
SELECT ROUND(
   (SELECT base FROM p WHERE name='baseline_net_2024')
 + 5 * ((SELECT base FROM p WHERE name='a320_in_service_share') * (SELECT base FROM p WHERE name='a320_size_factor') * k.rev_day * 365 / 1000.0
        * (SELECT base FROM p WHERE name='contribution_margin') - (SELECT base FROM p WHERE name='lease_cost_per_aircraft'))
 + (0.30 * (k.c_days + (SELECT base FROM p WHERE name='mro_epsilon') * k.addr_days) * k.rev_day / 1000.0
        * (SELECT base FROM p WHERE name='contribution_margin') - (SELECT base FROM p WHERE name='mro_run_cost'))
 + (SELECT base FROM p WHERE name='ban_revenue_loss') * (SELECT base FROM p WHERE name='route_net_recovery') * (SELECT base FROM p WHERE name='route_contribution'), 2) AS net_2026_base_pkr_b,
 ROUND(k.rev_day, 3) AS rev_per_aircraft_day_pkr_m, ROUND(k.c_days, 1) AS c_check_days_per_year, ROUND(k.addr_days, 1) AS addressable_days_per_year
FROM k;
