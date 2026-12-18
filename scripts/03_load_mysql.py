"""전처리 결과를 MySQL(nyc_crash)에 적재

먼저 sql/mysql/01_schema.sql을 실행해 테이블을 만든 뒤 실행한다.
접속 정보는 환경변수(MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD)로 받는다.
"""
import os
from pathlib import Path

import pandas as pd
import pymysql

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"

TABLES = [
    ("dim_factor", "dim_factor.csv", ["factor", "factor_ko", "factor_group", "group_order", "human_error", "iihs_type",
                                      "av_preventable", "adas_tech", "adas_eff_crash", "adas_eff_injury"]),
    ("fact_monthly", "monthly.csv", ["ym", "crashes", "injury_crashes", "injured", "killed", "ped_injured", "ped_killed",
                                     "cyc_injured", "cyc_killed", "mot_injured", "mot_killed", "injury_rate"]),
    ("fact_factor_year", "factor_year.csv", ["factor", "year", "ped_involved", "crashes", "injury_crashes", "injured", "killed"]),
    ("fact_hour_dow_borough", "hour_dow_borough.csv", ["hour", "dow", "dow_ko", "borough", "crashes", "injury_crashes",
                                                       "injured", "killed"]),
    ("crash_sample", "crash_ml.csv", ["unique_key", "ts", "year", "month", "hour", "dow", "weekend", "night", "borough",
                                      "lat", "lon", "factor1", "factor_group", "human_error", "iihs_type", "vehicle1",
                                      "vehicle1_group", "vehicle2_group", "two_wheeler", "n_vehicles", "has_location",
                                      "injured", "killed", "ped_hurt", "cyc_hurt", "injury"]),
]


def main():
    conn = pymysql.connect(host=os.getenv("MYSQL_HOST", "localhost"), user=os.getenv("MYSQL_USER", "root"),
                           password=os.getenv("MYSQL_PASSWORD", ""), database="nyc_crash", charset="utf8mb4")
    try:
        with conn.cursor() as cur:
            for table, file, cols in TABLES:
                df = pd.read_csv(P / file)[cols]
                df = df.astype(object).where(df.notna(), None)
                sql = f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join(['%s'] * len(cols))})"
                cur.executemany(sql, df.values.tolist())
                print(f"{table}: {len(df):,}행")
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    main()
