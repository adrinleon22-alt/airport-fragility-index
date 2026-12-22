-- Which cities did each airport really lose between 2019 and 2024?
--
-- Eurostat hides small routes, and the cutoff differs by airport (about 20,000 passengers a year
-- at small airports, 40,000 at mid-sized, 75,000 at big ones). A city missing in 2024 may just be hidden.
-- So we only judge cities whose 2019 traffic was at least twice what could be hidden today.
-- If such a city is missing in 2024, it has lost at least half its passengers for certain.
-- War-related losses (Russia, Ukraine, Belarus) are kept in their own column.
WITH cutoff AS (
    SELECT airport, MIN(passengers) AS smallest FROM routes WHERE year = 2024 GROUP BY airport
), before AS (
    SELECT airport, airport_name, city, country, SUM(passengers) AS pax,
           COUNT(DISTINCT partner) AS partner_airports
    FROM routes WHERE year = 2019 GROUP BY airport, city, country
), after AS (
    SELECT DISTINCT airport, city, country FROM routes WHERE year = 2024
), judged AS (
    SELECT b.*, a.city IS NULL AS lost, b.country IN ('RU','UA','BY') AS war
    FROM before b
    JOIN cutoff c ON c.airport = b.airport
    LEFT JOIN after a ON a.airport = b.airport AND a.city = b.city AND a.country = b.country
    WHERE b.pax >= 2 * c.smallest * b.partner_airports
)
SELECT airport_name,
       COUNT(*) AS cities_judged,
       SUM(lost AND NOT war) AS lost_cities,
       ROUND(100.0 * SUM(CASE WHEN lost AND NOT war THEN pax ELSE 0 END) / SUM(pax), 1) AS lost_share,
       ROUND(100.0 * SUM(CASE WHEN lost AND war THEN pax ELSE 0 END) / SUM(pax), 1) AS war_share,
       GROUP_CONCAT(CASE WHEN lost AND NOT war THEN city END, ', ') AS lost_list
FROM judged
GROUP BY airport
ORDER BY lost_share DESC;
