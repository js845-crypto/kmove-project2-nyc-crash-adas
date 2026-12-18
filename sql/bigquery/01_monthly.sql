-- 월별 사고·부상·사망 집계 (2012.07 ~ 2026.06)
-- 원본: bigquery-public-data.new_york_mv_collisions.nypd_mv_collisions (NYPD 교통사고 신고 데이터)
SELECT
  FORMAT_DATETIME('%Y-%m', timestamp)                         AS ym,
  COUNT(*)                                                    AS crashes,
  COUNTIF(number_of_persons_injured + number_of_persons_killed > 0) AS injury_crashes,
  SUM(number_of_persons_injured)                              AS injured,
  SUM(number_of_persons_killed)                               AS killed,
  SUM(number_of_pedestrians_injured)                          AS ped_injured,
  SUM(number_of_pedestrians_killed)                           AS ped_killed,
  SUM(number_of_cyclist_injured)                              AS cyc_injured,
  SUM(number_of_cyclist_killed)                               AS cyc_killed,
  SUM(number_of_motorist_injured)                             AS mot_injured,
  SUM(number_of_motorist_killed)                              AS mot_killed
FROM `bigquery-public-data.new_york_mv_collisions.nypd_mv_collisions`
GROUP BY ym
ORDER BY ym;
