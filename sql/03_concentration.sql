-- How dependent is each airport on a few cities in 2024?
-- hhi: squared shares added up (Herfindahl index). 10,000 = one city, near 0 = many small ones.
-- Shares use the official airport total, so hidden small routes count as "many small ones".
WITH city AS (
    SELECT airport, airport_name, city, SUM(passengers) AS pax
    FROM routes WHERE year = 2024 GROUP BY airport, city
), shares AS (
    SELECT c.*, 100.0 * c.pax / t.passengers AS share,
           ROW_NUMBER() OVER (PARTITION BY c.airport ORDER BY c.pax DESC) AS position
    FROM city c
    JOIN totals t ON t.airport = c.airport AND t.year = 2024 AND t.coverage = 'TOTAL'
)
SELECT airport_name,
       COUNT(*) AS cities_2024,
       ROUND(SUM(CASE WHEN position <= 3 THEN share END), 1) AS top3_share,
       ROUND(SUM(share * share)) AS hhi,
       GROUP_CONCAT(CASE WHEN position <= 3 THEN city END, ', ') AS top3_cities
FROM shares
GROUP BY airport
ORDER BY hhi DESC;
