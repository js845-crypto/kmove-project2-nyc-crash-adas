-- 1번 차량 사고 원인 × 연도 × 보행자 사상 여부 집계
-- 보행자 사상 여부는 보행자 자동긴급제동(AEB) 시나리오를 따로 적용하려고 나눴다.
SELECT
  IFNULL(contributing_factor_vehicle_1, 'Unspecified')             AS factor,
  EXTRACT(YEAR FROM timestamp)                                     AS year,
  (number_of_pedestrians_injured + number_of_pedestrians_killed) > 0 AS ped_involved,
  COUNT(*)                                                         AS crashes,
  COUNTIF(number_of_persons_injured + number_of_persons_killed > 0) AS injury_crashes,
  SUM(number_of_persons_injured)                                   AS injured,
  SUM(number_of_persons_killed)                                    AS killed
FROM `bigquery-public-data.new_york_mv_collisions.nypd_mv_collisions`
WHERE timestamp >= '2016-01-01'
GROUP BY factor, year, ped_involved
ORDER BY year, crashes DESC;
