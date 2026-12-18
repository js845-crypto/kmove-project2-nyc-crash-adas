# 뉴욕시 교통사고 데이터로 본 자율주행·ADAS의 사고 감소 잠재력
**How much could driver assistance and self-driving cut crashes? — NYC Motor Vehicle Collisions 2012–2026**

"교통사고의 대부분은 사람 실수"라는 말은 자율주행의 가장 큰 근거로 쓰입니다. 이 프로젝트는 뉴욕시 경찰(NYPD)의 교통사고 신고 데이터 약 227만 건으로 그 말을 직접 확인하고, 지금의 운전자 보조 기능(ADAS)과 자율주행이 실제로 막을 수 있는 사고가 얼마나 되는지 추정했습니다.

| 항목 | 내용 |
|---|---|
| 구분 | 개인 프로젝트 (K-Move 연수과정 2차 프로젝트) |
| 작성자 | 방주성 |
| 기간 | 2026.12 |
| 데이터 | NYPD Motor Vehicle Collisions, 2012.07 ~ 2026.06, 2,269,187건 (BigQuery 공개 데이터) |
| 주요 기술 | BigQuery SQL, Python, pandas, MySQL, XGBoost, SHAP, statsmodels, Power BI, Chart.js |
| 결과물 | [PDF 보고서](뉴욕교통사고_자율주행_보고서.pdf) · [HTML 대시보드](뉴욕교통사고_자율주행_대시보드.html) · 노트북 3개 · MySQL DB · Power BI 테이블 |

---

## 1. 분석 질문

1. 뉴욕시 교통사고에서 사람 실수는 어느 정도이고, 어떤 종류의 실수인가?
2. 사고가 났을 때 사람이 다치는 사고가 될지는 무엇에 좌우되는가? → **XGBoost + SHAP**
3. 앞으로 12개월(2026.06 ~ 2027.05) 사고와 부상자는? → **월별 시계열 예측**
4. ADAS와 자율주행이 보급되면 사고·부상이 얼마나 줄 수 있는가? → **시나리오 분석**

## 2. 핵심 결과

| | 결과 |
|---|---|
| 사고 추세 | 2025년 사고 85,546건으로 2019년보다 **60% 감소**, 부상자는 19%만 감소 → 부상 사고 비율 21.5% → **43.7%** |
| 사람 실수 | 원인이 기록된 사고의 **94.4%가 운전자 요인** (원인 미상 30.2%는 제외) |
| 실수의 종류 | 인지 오류 37.5% · 운전불능 4.2% · **판단·조작 실수 52.7%** (IIHS 분류) |
| 부상 위험 모델 | XGBoost ROC-AUC **0.718** (2025년 평가), 로지스틱 회귀 0.692 |
| 가장 큰 위험 요인 | **이륜차·자전거·PM 포함 여부**(SHAP 27.5%) > 사고 원인(17.4%) > 차량 수(9.3%) |
| 12개월 예측 | 사고 79,851건(-6.7%), 부상자 50,058명(+0.6%) — 사고는 줄어도 부상자는 그대로 |
| ADAS 전면 보급 | 사고 **-8.8%**, 부상자 -11.2% |
| 자율주행 (IIHS 기준) | 사고 **-29.1%**, 부상자 -30.1% → IIHS 연구의 "약 3분의 1"과 비슷 |

정리하면, 사고 대부분이 사람 실수인 건 맞지만 그중 '잘 못 봐서' 생긴 사고는 절반이 안 되고 '판단을 잘못해서' 생긴 사고가 더 많습니다. 그래서 자율주행의 안전 효과는 센서 성능보다 **얼마나 보수적으로 판단하느냐**에 달려 있다는 결론을 얻었습니다.

---

## 3. 데이터 수집과 전처리

### 3.1 수집 — BigQuery
227만 건을 통째로 받지 않고 BigQuery 안에서 집계한 뒤 결과만 CSV로 받았습니다.

| 쿼리 | 결과 | 행 수 |
|---|---|---|
| `sql/bigquery/01_monthly.sql` | 월별 사고·부상·사망 (보행자/자전거/운전자) | 168 |
| `sql/bigquery/02_factor_year.sql` | 원인 × 연도 × 보행자 사상 여부 | 1,087 |
| `sql/bigquery/03_hour_weekday_borough.sql` | 시간 × 요일 × 자치구 (2022 ~ 2025) | 1,008 |
| `sql/bigquery/04_crash_sample.sql` | 사고 단위 표본 (2022 ~ 2025, 해시 1/16 고정 추출) | 23,433 |

### 3.2 전처리 — `scripts/02_preprocess.py`
- **원인 코드 사전**: 원인 코드 64개(대소문자만 다른 코드 통합)를 11개 그룹으로 묶고, 운전자 요인 여부와 IIHS 오류 유형(인지 / 운전불능 / 판단·조작)을 붙임
- **ADAS 매칭**: 원인에 맞는 기능과 IIHS·HLDI(2023) 실도로 효과 연결 (예: 안전거리 미확보 → 자동긴급제동, 사고 -50% · 부상 사고 -56%)
- **차종 정리**: 자유 입력이라 제각각인 차종 표기를 12개 그룹으로
- **목표값**: 부상·사망 1명 이상 = 1 (보행자·자전거 사상자 수는 결과 자체라 입력에서 제외)

### 3.3 MySQL — `sql/mysql/`
`nyc_crash` DB에 원인 사전(`dim_factor`)과 월별·원인별·시간대별 사실 테이블, 사고 표본 테이블을 만들고 탐색 결과를 SQL로 다시 검증했습니다. 윈도 함수로 전년 대비 증감과 연도별 원인 순위를 구하고, 시나리오 B도 SQL로 계산해 파이썬 결과(감소 사고 7,499건)와 같은지 확인했습니다.

---

## 4. 분석

### 4.1 탐색 — [`notebooks/01_eda.ipynb`](notebooks/01_eda.ipynb)
![연도별 추세](figures/fig01_yearly_trend.png)
![원인 그룹](figures/fig02_factor_group_2025.png)

- 가장 많은 원인은 운전 부주의(26.2%), 부상 비율이 가장 높은 원인은 보행자·자전거 측 요인(82.6%)과 양보 위반·신호 무시 같은 판단·조작 실수(60.6%)
- 사고는 평일 15 ~ 17시에 많고, 부상 사고 비율은 저녁 18 ~ 21시(약 47%)가 가장 높음. 새벽은 오히려 34%로 가장 낮음

### 4.2 부상 위험 모델 — [`notebooks/02_injury_model_shap.ipynb`](notebooks/02_injury_model_shap.ipynb)
2022 ~ 2024년으로 학습하고 2025년으로 평가했습니다(시간 순서 분리). XGBoost는 2024년을 검증 구간으로 조기 종료해 트리 수를 정했습니다.

| 모델 | ROC-AUC | PR-AUC | 정확도 | F1 |
|---|---|---|---|---|
| 기준선(평균 비율) | 0.500 | 0.448 | 0.552 | 0.000 |
| 로지스틱 회귀 | 0.692 | 0.671 | 0.658 | 0.484 |
| **XGBoost** | **0.718** | **0.693** | **0.672** | **0.513** |

![SHAP 범주별](figures/fig08_shap_category.png)

예측 확률 상위 10% 사고는 실제로 88.9%가 부상 사고였고, 하위 10%는 17.4%였습니다. 신고 데이터에 속도·충돌 방향 정보가 없어 성능은 0.7 수준이라, 개별 사고 예측보다 **위험 요인 비교**에 썼습니다.

### 4.3 예측 — [`notebooks/03_forecast_scenario.ipynb`](notebooks/03_forecast_scenario.ipynb)
2025.06 ~ 2026.05 12개월 백테스트로 모델을 골랐습니다.

| 대상 | 선택 모델 | MAPE | 기준선(작년 같은 달) 대비 오차 감소 |
|---|---|---|---|
| 사고 건수 | 로그 추세·계절 회귀 | 3.66% | 19.3% |
| 부상자 수 | 지수평활(ETS, 감쇠 추세·곱셈 계절성) | 2.90% | 40.9% |

![예측](figures/fig11_forecast.png)

### 4.4 시나리오 (2025년 기준)

| 시나리오 | 가정 | 사고 감소 | 부상자 감소 |
|---|---|---|---|
| A. ADAS 50% 보급 | B의 효과가 차량 절반에 적용 | 4.4% | 5.6% |
| B. ADAS 전면 보급 | 원인에 맞는 기능 1개씩, IIHS·HLDI 실도로 효과 | 8.8% | 11.2% |
| C. 자율주행 (IIHS 기준) | 인지 오류·운전불능 사고 모두 방지 | 29.1% | 30.1% |
| D. 운전자 요인 전부 제거 | 이론상 최대치 | 65.9% | 69.8% |

![시나리오](figures/fig12_scenario.png)

### 한계
- 원인 코드는 출동 경찰관이 1번 차량에 대해 적은 것이고 30%가 '미상'이라 B ~ D는 실제보다 작게 나왔을 수 있음
- ADAS 효과는 미국 전체 신고 사고 기준이라 뉴욕 같은 저속·밀집 도로와 다를 수 있고, 기능 간 중복 효과는 고려하지 않음
- 모델은 1/16 표본으로 학습, 예측은 최근 추세가 이어진다는 가정

---

## 5. 대시보드
- **HTML 대시보드** [`뉴욕교통사고_자율주행_대시보드.html`](뉴욕교통사고_자율주행_대시보드.html): 현황 / 사고 원인 / 언제·어디서 / 부상 위험 모델 / 예측·시나리오 5개 탭. 내려받아 브라우저로 열면 됩니다.
- **Power BI**: [`powerbi/`](powerbi) 폴더에 별 모양 구조의 테이블(CSV·엑셀), DAX 측정값(`measures.dax`), 페이지 설계(`대시보드_설계.md`)

## 6. 폴더 구조

```
├── sql/
│   ├── bigquery/        수집 쿼리 4개
│   └── mysql/           01_schema.sql (DB·테이블), 02_eda.sql (탐색·검증 쿼리)
├── scripts/
│   ├── 01_collect_bigquery.py   BigQuery → data/raw
│   ├── 02_preprocess.py         원인 사전·차종 그룹·ML 입력 → data/processed
│   ├── 03_load_mysql.py         MySQL 적재 (접속 정보는 환경변수)
│   ├── 04_build_powerbi.py      Power BI 테이블
│   ├── 05_build_dashboard.py    HTML 대시보드
│   └── 06_build_report.js       보고서 (docx → PDF)
├── notebooks/           01 탐색 · 02 부상 위험 모델 · 03 예측·시나리오
├── data/raw/            BigQuery 수집 결과
├── data/processed/      전처리 결과 (crash_ml.csv는 02_preprocess.py로 생성)
├── models/              xgb_injury.json
├── results/             모델 성능, SHAP, 예측, 시나리오 표
├── figures/             그래프 12개
└── powerbi/             Power BI용 테이블·측정값
```

## 7. 실행 순서

```bash
pip install -r requirements.txt
python scripts/01_collect_bigquery.py     # GCP_PROJECT 환경변수 필요 (data/raw에 결과가 있으면 생략 가능)
python scripts/02_preprocess.py
jupyter nbconvert --execute --to notebook --inplace notebooks/*.ipynb
python scripts/04_build_powerbi.py
python scripts/05_build_dashboard.py
```

## 참고 자료
- NYC Open Data, Motor Vehicle Collisions – Crashes / BigQuery `bigquery-public-data.new_york_mv_collisions`
- NHTSA (2015). Critical Reasons for Crashes Investigated in the National Motor Vehicle Crash Causation Survey
- IIHS·HLDI (2023). Real-world benefits of crash avoidance technologies
- Mueller, Cicchino & Zuby (2020). What humanlike errors do autonomous vehicles need to avoid to maximize safety? (IIHS)
