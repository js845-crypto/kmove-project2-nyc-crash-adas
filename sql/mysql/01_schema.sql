-- 뉴욕시 교통사고 분석 DB (MySQL 8)
-- 차원: 원인 코드 사전 / 사실: 월별·원인별·시간대별 집계 + 머신러닝용 사고 표본
CREATE DATABASE IF NOT EXISTS nyc_crash DEFAULT CHARACTER SET utf8mb4;
USE nyc_crash;

DROP TABLE IF EXISTS crash_sample;
DROP TABLE IF EXISTS fact_hour_dow_borough;
DROP TABLE IF EXISTS fact_factor_year;
DROP TABLE IF EXISTS fact_monthly;
DROP TABLE IF EXISTS dim_factor;

CREATE TABLE dim_factor (
    factor          VARCHAR(80)  NOT NULL PRIMARY KEY COMMENT 'NYPD 원인 코드 (contributing_factor_vehicle_1)',
    factor_ko       VARCHAR(40)  NOT NULL,
    factor_group    VARCHAR(20)  NOT NULL COMMENT '11개 원인 그룹',
    group_order     TINYINT,
    human_error     TINYINT      NOT NULL COMMENT '1 = 운전자 요인',
    iihs_type       VARCHAR(10)  NOT NULL COMMENT '인지 / 운전불능 / 판단·조작 / 해당 없음',
    av_preventable  TINYINT      NOT NULL COMMENT '1 = 인지 오류·운전불능 (IIHS 2020 기준 자율주행이 막을 수 있는 유형)',
    adas_tech       VARCHAR(20),
    adas_eff_crash  DECIMAL(4,2) COMMENT 'ADAS 사고 감소율',
    adas_eff_injury DECIMAL(4,2) COMMENT 'ADAS 부상 사고 감소율'
);

CREATE TABLE fact_monthly (
    ym              CHAR(7)  NOT NULL PRIMARY KEY,
    crashes         INT, injury_crashes INT, injured INT, killed INT,
    ped_injured     INT, ped_killed INT, cyc_injured INT, cyc_killed INT,
    mot_injured     INT, mot_killed INT,
    injury_rate     DECIMAL(6,4)
);

CREATE TABLE fact_factor_year (
    factor          VARCHAR(80) NOT NULL,
    year            SMALLINT    NOT NULL,
    ped_involved    TINYINT     NOT NULL COMMENT '보행자 사상 여부',
    crashes         INT, injury_crashes INT, injured INT, killed INT,
    PRIMARY KEY (factor, year, ped_involved),
    FOREIGN KEY (factor) REFERENCES dim_factor(factor)
);

CREATE TABLE fact_hour_dow_borough (
    hour            TINYINT     NOT NULL,
    dow             TINYINT     NOT NULL COMMENT '1=일 ~ 7=토 (BigQuery DAYOFWEEK)',
    dow_ko          CHAR(1),
    borough         VARCHAR(15) NOT NULL,
    crashes         INT, injury_crashes INT, injured INT, killed INT,
    PRIMARY KEY (hour, dow, borough)
);

CREATE TABLE crash_sample (
    unique_key      BIGINT      NOT NULL PRIMARY KEY,
    ts              DATETIME    NOT NULL,
    year            SMALLINT, month TINYINT, hour TINYINT,
    dow             TINYINT     COMMENT '0=월 ~ 6=일',
    weekend         TINYINT, night TINYINT,
    borough         VARCHAR(15),
    lat             DECIMAL(8,4), lon DECIMAL(8,4),
    factor1         VARCHAR(80),
    factor_group    VARCHAR(20),
    human_error     TINYINT, iihs_type VARCHAR(10),
    vehicle1        VARCHAR(60), vehicle1_group VARCHAR(10), vehicle2_group VARCHAR(10),
    two_wheeler     TINYINT, n_vehicles TINYINT, has_location TINYINT,
    injured         SMALLINT, killed SMALLINT, ped_hurt SMALLINT, cyc_hurt SMALLINT,
    injury          TINYINT     COMMENT '목표값: 부상·사망 1명 이상',
    INDEX idx_year (year),
    INDEX idx_group (factor_group)
);
