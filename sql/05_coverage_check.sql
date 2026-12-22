-- Sanity check: how much of the official total do the listed routes add up to,
-- and what is the smallest route Eurostat lists for each airport?
WITH r AS (
    SELECT airport, year, SUM(passengers) AS listed, MIN(passengers) AS smallest
    FROM routes GROUP BY airport, year
), t AS (
    SELECT airport, airport_name, year, SUM(passengers) AS official
    FROM totals WHERE coverage = 'TOTAL' GROUP BY airport, year
)
SELECT t.airport_name,
       ROUND(100.0 * SUM(CASE WHEN t.year = 2019 THEN listed END)
                   / SUM(CASE WHEN t.year = 2019 THEN official END), 1) AS coverage_2019,
       ROUND(100.0 * SUM(CASE WHEN t.year = 2024 THEN listed END)
                   / SUM(CASE WHEN t.year = 2024 THEN official END), 1) AS coverage_2024,
       SUM(CASE WHEN t.year = 2019 THEN smallest END) AS smallest_route_2019,
       SUM(CASE WHEN t.year = 2024 THEN smallest END) AS smallest_route_2024
FROM t JOIN r ON r.airport = t.airport AND r.year = t.year
WHERE t.year IN (2019, 2024)
GROUP BY t.airport ORDER BY coverage_2019;
