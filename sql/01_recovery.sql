-- How far is each airport from its 2019 passengers? (official airport totals)
SELECT airport_name,
       SUM(CASE WHEN year = 2019 THEN passengers END) AS pax_2019,
       SUM(CASE WHEN year = 2024 THEN passengers END) AS pax_2024,
       ROUND(100.0 * SUM(CASE WHEN year = 2024 THEN passengers END)
                   / SUM(CASE WHEN year = 2019 THEN passengers END), 1) AS recovery_2024,
       ROUND(100.0 * SUM(CASE WHEN year = 2025 THEN passengers END)
                   / SUM(CASE WHEN year = 2019 THEN passengers END), 1) AS recovery_2025
FROM totals
WHERE coverage = 'TOTAL'
GROUP BY airport
ORDER BY recovery_2024;
