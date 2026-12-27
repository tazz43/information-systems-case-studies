-- 02_queries.sql - analysis queries (each block starts with "-- Qn:" and is run by build_db.py)

-- Q1: Season totals by scenario (17 home matches)
SELECT scenario,
       ROUND(AVG(empty))                       AS avg_empty_seats,
       ROUND(SUM(resold))                      AS seats_resold,
       ROUND(SUM(fee_revenue))                 AS fee_revenue_eur,
       ROUND(SUM(gross_concessions))           AS gross_concessions_eur,
       ROUND(SUM(late_fans))                   AS late_entrants
FROM match_result
GROUP BY scenario
ORDER BY CASE scenario WHEN 'asis' THEN 0 WHEN 'conservative' THEN 1 WHEN 'base' THEN 2 ELSE 3 END;

-- Q2: Season uplift vs As-Is by scenario
SELECT scenario,
       ROUND(SUM(club_value))                   AS club_value_eur,
       ROUND(SUM(gross_concession_uplift))      AS gross_concession_uplift_eur,
       ROUND(SUM(recovered_seats))              AS recovered_seats,
       ROUND(SUM(fan_hours_saved))              AS fan_hours_saved
FROM v_delta
GROUP BY scenario
ORDER BY CASE scenario WHEN 'conservative' THEN 1 WHEN 'base' THEN 2 ELSE 3 END;

-- Q3: Where does the base-case value arise? By fixture day type
SELECT f.day_type, COUNT(*) AS matches,
       ROUND(SUM(d.club_value))                                        AS club_value_eur,
       ROUND(100.0 * SUM(d.club_value) / SUM(SUM(d.club_value)) OVER (), 1) AS share_pct,
       ROUND(SUM(d.recovered_seats))                                   AS recovered_seats
FROM v_delta d JOIN fixture f USING (match_id)
WHERE d.scenario = 'base'
GROUP BY f.day_type
ORDER BY club_value_eur DESC;

-- Q4: By demand tier (club statement names four highest-demand fixtures)
SELECT f.demand_tier, COUNT(*) AS matches,
       ROUND(AVG(a.empty))                       AS avg_empty_seats_today,
       ROUND(SUM(d.club_value))                  AS club_value_eur
FROM v_delta d
JOIN fixture f USING (match_id)
JOIN match_result a ON a.match_id = d.match_id AND a.scenario = 'asis'
WHERE d.scenario = 'base'
GROUP BY f.demand_tier;

-- Q5: Ranked matches by base-case uplift, with running share (window functions)
SELECT RANK() OVER (ORDER BY d.club_value DESC)                       AS rnk,
       f.opponent, f.day_type,
       ROUND(d.club_value)                                            AS club_value_eur,
       ROUND(100.0 * SUM(d.club_value) OVER (ORDER BY d.club_value DESC, f.match_id)
                   / SUM(d.club_value) OVER (), 1)                    AS cumulative_pct
FROM v_delta d JOIN fixture f USING (match_id)
WHERE d.scenario = 'base'
ORDER BY rnk
LIMIT 6;

-- Q6: Seasonality - base-case value by calendar month
SELECT SUBSTR(f.date_start, 1, 7) AS month, COUNT(*) AS matches, ROUND(SUM(d.club_value)) AS club_value_eur
FROM v_delta d JOIN fixture f USING (match_id)
WHERE d.scenario = 'base'
GROUP BY SUBSTR(f.date_start, 1, 7)
ORDER BY month;

-- Q7: Fan experience today vs base case (attendance-weighted)
SELECT scenario,
       ROUND(SUM(gate_mean_wait * attendance) / SUM(attendance), 2)       AS gate_wait_min,
       ROUND(100.0 * SUM(late_fans) / SUM(attendance), 1)                 AS late_entrants_pct,
       ROUND(100.0 * SUM(ht_lost_share * attendance) / SUM(attendance), 1) AS halftime_sales_lost_pct
FROM match_result
WHERE scenario IN ('asis', 'base')
GROUP BY scenario
ORDER BY scenario;

-- Q8: Data-quality checks (every row should show 0 violations)
SELECT 'fixtures not equal to 17' AS check_name, ABS(COUNT(*) - 17) AS violations FROM fixture
UNION ALL SELECT 'results missing (expect 17 per scenario)', ABS((SELECT COUNT(*) FROM match_result) - 17 * (SELECT COUNT(*) FROM scenario))
UNION ALL SELECT 'resold greater than no-shows', COUNT(*) FROM match_result WHERE resold > no_shows + 1e-6
UNION ALL SELECT 'attendance above capacity', COUNT(*) FROM match_result m WHERE attendance > (SELECT base FROM parameter WHERE key = 'capacity') + 1e-6
UNION ALL SELECT 'parameter without cited status', COUNT(*) FROM parameter WHERE status NOT IN ('SOURCED','ASSUMED');
