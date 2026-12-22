-- Is the missing traffic domestic or international? (official airport totals)
WITH t AS (
    SELECT airport, airport_name,
           SUM(CASE WHEN coverage='NAT'  AND year=2019 THEN passengers END) AS nat_19,
           SUM(CASE WHEN coverage='NAT'  AND year=2024 THEN passengers END) AS nat_24,
           SUM(CASE WHEN coverage='INTL' AND year=2019 THEN passengers END) AS intl_19,
           SUM(CASE WHEN coverage='INTL' AND year=2024 THEN passengers END) AS intl_24
    FROM totals GROUP BY airport
)
SELECT airport_name,
       ROUND(100.0 * nat_19 / (nat_19 + intl_19), 1) AS domestic_share_2019,
       ROUND(100.0 * nat_24 / nat_19, 1)             AS domestic_recovery,
       ROUND(100.0 * intl_24 / intl_19, 1)           AS international_recovery
FROM t ORDER BY domestic_share_2019 DESC;
