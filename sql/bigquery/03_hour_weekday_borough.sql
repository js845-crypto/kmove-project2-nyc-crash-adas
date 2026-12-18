-- 시간대 × 요일 × 자치구 집계 (2022 ~ 2025, 코로나 이후 4개년)
SELECT
  EXTRACT(HOUR FROM timestamp)                                     AS hour,
  EXTRACT(DAYOFWEEK FROM timestamp)                                AS dow,      -- 1=일 ... 7=토
  IFNULL(borough, 'UNKNOWN')                                       AS borough,
  COUNT(*)                                                         AS crashes,
  COUNTIF(number_of_persons_injured + number_of_persons_killed > 0) AS injury_crashes,
  SUM(number_of_persons_injured)                                   AS injured,
  SUM(number_of_persons_killed)                                    AS killed
FROM `bigquery-public-data.new_york_mv_collisions.nypd_mv_collisions`
WHERE timestamp >= '2022-01-01' AND timestamp < '2026-01-01'
GROUP BY hour, dow, borough
ORDER BY hour, dow, borough;
