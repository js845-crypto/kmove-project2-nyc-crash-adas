-- 머신러닝용 사고 단위 표본 (2022 ~ 2025)
-- unique_key 해시값으로 1/16을 고정 추출해서 다시 돌려도 같은 표본이 나오게 했다.
SELECT
  unique_key,
  FORMAT_DATETIME('%Y-%m-%d %H:%M', timestamp)      AS ts,
  IFNULL(borough, 'UNKNOWN')                        AS borough,
  ROUND(latitude, 4)                                AS lat,
  ROUND(longitude, 4)                               AS lon,
  IFNULL(contributing_factor_vehicle_1, 'Unspecified') AS factor1,
  IFNULL(contributing_factor_vehicle_2, '')         AS factor2,
  IFNULL(vehicle_type_code1, '')                    AS vehicle1,
  IFNULL(vehicle_type_code2, '')                    AS vehicle2,
  (IF(vehicle_type_code1 IS NULL, 0, 1) + IF(vehicle_type_code2 IS NULL, 0, 1)
   + IF(vehicle_type_code_3 IS NULL, 0, 1) + IF(vehicle_type_code_4 IS NULL, 0, 1)
   + IF(vehicle_type_code_5 IS NULL, 0, 1))         AS n_vehicles,
  number_of_persons_injured                         AS injured,
  number_of_persons_killed                          AS killed,
  number_of_pedestrians_injured + number_of_pedestrians_killed AS ped_hurt,
  number_of_cyclist_injured + number_of_cyclist_killed         AS cyc_hurt
FROM `bigquery-public-data.new_york_mv_collisions.nypd_mv_collisions`
WHERE timestamp >= '2022-01-01' AND timestamp < '2026-01-01'
  AND MOD(ABS(FARM_FINGERPRINT(CAST(unique_key AS STRING))), 16) = 0;
