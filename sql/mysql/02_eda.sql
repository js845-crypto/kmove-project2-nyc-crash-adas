-- 탐색 쿼리 (노트북 결과를 SQL로도 확인)
USE nyc_crash;

-- 1) 연도별 사고·부상·사망과 전년 대비 증감 (윈도 함수)
SELECT LEFT(ym, 4)                                     AS 연도,
       SUM(crashes)                                    AS 사고,
       SUM(injured)                                    AS 부상자,
       SUM(killed)                                     AS 사망자,
       ROUND(SUM(injury_crashes) / SUM(crashes) * 100, 1) AS 부상사고비율,
       ROUND((SUM(crashes) / LAG(SUM(crashes)) OVER (ORDER BY LEFT(ym, 4)) - 1) * 100, 1) AS 사고_전년비
FROM fact_monthly
WHERE ym BETWEEN '2013-01' AND '2025-12'
GROUP BY LEFT(ym, 4)
ORDER BY 연도;

-- 2) 2025년 원인 그룹별 비중과 부상 사고 비율
SELECT d.factor_group                                         AS 원인그룹,
       SUM(f.crashes)                                         AS 사고,
       ROUND(SUM(f.crashes) / SUM(SUM(f.crashes)) OVER () * 100, 1) AS 비중,
       ROUND(SUM(f.injury_crashes) / SUM(f.crashes) * 100, 1)  AS 부상사고비율,
       SUM(f.killed)                                          AS 사망자
FROM fact_factor_year f
JOIN dim_factor d ON d.factor = f.factor
WHERE f.year = 2025
GROUP BY d.factor_group, d.group_order
ORDER BY d.group_order;

-- 3) 운전자 요인 비중: 전체 대비 / 원인이 기록된 사고 대비
SELECT f.year,
       ROUND(SUM(f.crashes * d.human_error) / SUM(f.crashes) * 100, 1) AS 전체대비,
       ROUND(SUM(f.crashes * d.human_error)
             / SUM(CASE WHEN d.factor_group <> '기타·미상' THEN f.crashes END) * 100, 1) AS 원인기록대비,
       ROUND(SUM(f.crashes * d.av_preventable)
             / SUM(CASE WHEN d.factor_group <> '기타·미상' THEN f.crashes END) * 100, 1) AS 인지_운전불능
FROM fact_factor_year f
JOIN dim_factor d ON d.factor = f.factor
WHERE f.year BETWEEN 2016 AND 2025
GROUP BY f.year
ORDER BY f.year;

-- 4) 연도별 사고가 가장 많은 원인 TOP 3 (미상 제외)
SELECT 연도, 순위, 원인, 사고
FROM (
    SELECT f.year AS 연도, d.factor_ko AS 원인, SUM(f.crashes) AS 사고,
           ROW_NUMBER() OVER (PARTITION BY f.year ORDER BY SUM(f.crashes) DESC) AS 순위
    FROM fact_factor_year f
    JOIN dim_factor d ON d.factor = f.factor
    WHERE d.factor_group <> '기타·미상'
    GROUP BY f.year, d.factor_ko
) t
WHERE 순위 <= 3
ORDER BY 연도, 순위;

-- 5) 시간대별 부상 사고 비율 상위 5
SELECT hour AS 시,
       SUM(crashes) AS 사고,
       ROUND(SUM(injury_crashes) / SUM(crashes) * 100, 1) AS 부상사고비율
FROM fact_hour_dow_borough
GROUP BY hour
ORDER BY 부상사고비율 DESC
LIMIT 5;

-- 6) 표본: 이륜차·PM 포함 여부와 원인 그룹별 부상 비율
SELECT factor_group,
       ROUND(AVG(CASE WHEN two_wheeler = 1 THEN injury END) * 100, 1) AS 이륜차PM_포함,
       ROUND(AVG(CASE WHEN two_wheeler = 0 THEN injury END) * 100, 1) AS 미포함,
       COUNT(*) AS 표본
FROM crash_sample
GROUP BY factor_group
ORDER BY 표본 DESC;

-- 7) 시나리오 B (ADAS 전면 보급) — 보행자 사상 사고는 보행자 감지 AEB(27% / 30%) 적용
SELECT ROUND(SUM(f.crashes * IF(f.ped_involved = 1, 0.27, d.adas_eff_crash)))  AS 감소사고,
       ROUND(SUM(f.crashes * IF(f.ped_involved = 1, 0.27, d.adas_eff_crash)) / SUM(f.crashes) * 100, 1) AS 감소율,
       ROUND(SUM(f.injured * IF(f.ped_involved = 1, 0.30, d.adas_eff_injury))) AS 감소부상자
FROM fact_factor_year f
JOIN dim_factor d ON d.factor = f.factor
WHERE f.year = 2025;
