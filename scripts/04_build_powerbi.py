"""Power BI용 테이블 만들기 (powerbi/ 폴더)

별 모양 구조
    dim_month (ym)        ─┬─ fact_monthly        월별 실적 + 예측
                           └─ fact_forecast
    dim_factor (factor)   ─┬─ fact_factor_year     원인 × 연도 × 보행자 여부
    dim_borough (borough) ─┴─ fact_hour_dow_borough
    단독 테이블: fact_scenario, fact_scenario_tech, fact_model_metrics, fact_shap_importance, fact_shap_category

CSV(UTF-8 BOM)와 같은 내용을 시트별로 담은 엑셀 파일을 함께 만든다.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P, R, OUT = ROOT / "data" / "processed", ROOT / "results", ROOT / "powerbi"
OUT.mkdir(exist_ok=True)


def main():
    monthly = pd.read_csv(P / "monthly.csv")
    fc = pd.read_csv(R / "forecast_2026_2027.csv")
    tables = {}

    months = pd.date_range("2012-07-01", "2027-05-01", freq="MS")
    tables["dim_month"] = pd.DataFrame({
        "ym": months.strftime("%Y-%m"), "date": months.strftime("%Y-%m-%d"),
        "year": months.year, "month": months.month,
        "구분": ["예측" if d >= pd.Timestamp("2026-06-01") else "실적" for d in months]})

    tables["fact_monthly"] = monthly
    wide = fc.pivot_table(index="ym", columns="대상", values=["예측", "하한", "상한"]).round(0)
    wide.columns = [f"{t}_{k}".replace("crashes", "사고").replace("injured", "부상자") for k, t in wide.columns]
    tables["fact_forecast"] = wide.reset_index()

    dim = pd.read_csv(P / "dim_factor.csv")
    tables["dim_factor"] = dim
    tables["fact_factor_year"] = pd.read_csv(P / "factor_year.csv")[
        ["factor", "year", "ped_involved", "crashes", "injury_crashes", "injured", "killed"]]

    hdb = pd.read_csv(P / "hour_dow_borough.csv")
    tables["fact_hour_dow_borough"] = hdb
    names = {"BROOKLYN": "브루클린", "QUEENS": "퀸스", "MANHATTAN": "맨해튼", "BRONX": "브롱크스",
             "STATEN ISLAND": "스태튼아일랜드", "UNKNOWN": "미기재"}
    tables["dim_borough"] = pd.DataFrame({"borough": list(names), "자치구": list(names.values()),
                                          "정렬": range(1, len(names) + 1)})

    tables["fact_scenario"] = pd.read_csv(R / "scenario_2025.csv")
    tables["fact_scenario_forecast"] = pd.read_csv(R / "scenario_forecast.csv")
    tables["fact_scenario_tech"] = pd.read_csv(R / "scenario_by_tech.csv")
    tables["fact_model_metrics"] = pd.read_csv(R / "model_metrics.csv")
    tables["fact_backtest"] = pd.read_csv(R / "forecast_backtest.csv")
    tables["fact_shap_importance"] = pd.read_csv(R / "shap_importance.csv")
    tables["fact_shap_category"] = pd.read_csv(R / "shap_by_category.csv")

    with pd.ExcelWriter(OUT / "nyc_crash_powerbi_data.xlsx") as xl:
        for name, df in tables.items():
            df.to_csv(OUT / f"{name}.csv", index=False, encoding="utf-8-sig")
            df.to_excel(xl, sheet_name=name[:31], index=False)
            print(f"{name:24s} {df.shape}")


if __name__ == "__main__":
    main()
