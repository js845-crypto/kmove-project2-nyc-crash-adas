"""BigQuery 공개 데이터에서 분석용 테이블 수집

원본: bigquery-public-data.new_york_mv_collisions.nypd_mv_collisions
      (NYC Open Data 'Motor Vehicle Collisions - Crashes'를 BigQuery에 올려 둔 공개 데이터셋)

227만 건을 통째로 받지 않고, 집계는 BigQuery 안에서 끝낸 뒤 결과만 CSV로 받는다.
머신러닝용 사고 단위 데이터만 2022~2025년 1/16 표본(약 2.3만 건)으로 받는다.

실행 전 준비
    pip install google-cloud-bigquery db-dtypes
    gcloud auth application-default login
    set GCP_PROJECT=내-프로젝트-ID      (쿼리 비용이 청구될 프로젝트)
"""
import os
from pathlib import Path

from google.cloud import bigquery

ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = ROOT / "sql" / "bigquery"
OUT = ROOT / "data" / "raw"
OUT.mkdir(parents=True, exist_ok=True)

JOBS = {
    "01_monthly.sql": "nyc_monthly.csv",
    "02_factor_year.sql": "nyc_factor_year.csv",
    "03_hour_weekday_borough.sql": "nyc_hour_dow_borough.csv",
    "04_crash_sample.sql": "nyc_crash_sample_2022_2025.csv",
}


def main():
    client = bigquery.Client(project=os.environ["GCP_PROJECT"])
    for sql_file, csv_name in JOBS.items():
        sql = (SQL_DIR / sql_file).read_text(encoding="utf-8")
        job = client.query(sql)
        df = job.to_dataframe()
        df.to_csv(OUT / csv_name, index=False, encoding="utf-8")
        mb = (job.total_bytes_processed or 0) / 1024 ** 2
        print(f"{sql_file} → {csv_name}: {len(df):,}행 (스캔 {mb:,.0f} MB)")


if __name__ == "__main__":
    main()
