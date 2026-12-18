"""전처리: 원인 코드 사전(dim_factor), 차종 그룹, 머신러닝 입력 테이블 만들기

입력  data/raw/*.csv           (01_collect_bigquery.py 결과)
출력  data/processed/*.csv

원인 분류 기준
- 그룹: NYPD 원인 코드 60여 개를 비슷한 성격끼리 12개로 묶음
- 인적 요인 여부: 운전자 행동·상태가 원인인 코드
- IIHS 오류 유형: Mueller et al.(2020, IIHS)의 분류를 따라
    인지(sensing/perceiving) / 운전불능(incapacitation) / 판단·조작(predicting·planning·execution)
  자율주행차가 '사람보다 잘 보고, 졸거나 취하지 않는다'는 것만으로 막을 수 있는 건 앞의 두 유형
- ADAS 매칭: 원인 코드가 가리키는 사고 유형에 맞는 운전자 보조 기능과
  IIHS·HLDI(2023) 실도로 효과(사고 감소율 / 부상 사고 감소율)
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)

# (원인 코드, 한글명, 그룹, 인적요인, IIHS 유형)
FACTORS = [
    ("Driver Inattention/Distraction", "운전 부주의·주의 분산", "주의 분산·인지 오류", 1, "인지"),
    ("Passenger Distraction", "동승자로 인한 주의 분산", "주의 분산·인지 오류", 1, "인지"),
    ("Outside Car Distraction", "차 밖 요인으로 인한 주의 분산", "주의 분산·인지 오류", 1, "인지"),
    ("Cell Phone (hand-Held)", "휴대전화 사용(손에 들고)", "주의 분산·인지 오류", 1, "인지"),
    ("Cell Phone (hand-held)", "휴대전화 사용(손에 들고)", "주의 분산·인지 오류", 1, "인지"),
    ("Cell Phone (hands-free)", "휴대전화 사용(핸즈프리)", "주의 분산·인지 오류", 1, "인지"),
    ("Texting", "문자 메시지", "주의 분산·인지 오류", 1, "인지"),
    ("Using On Board Navigation Device", "내비게이션 조작", "주의 분산·인지 오류", 1, "인지"),
    ("Other Electronic Device", "기타 전자기기", "주의 분산·인지 오류", 1, "인지"),
    ("Listening/Using Headphones", "헤드폰 사용", "주의 분산·인지 오류", 1, "인지"),
    ("Eating or Drinking", "음식 섭취", "주의 분산·인지 오류", 1, "인지"),
    ("View Obstructed/Limited", "시야 가림", "주의 분산·인지 오류", 1, "인지"),
    ("Glare", "눈부심", "주의 분산·인지 오류", 1, "인지"),
    ("Failure to Yield Right-of-Way", "양보 의무 위반", "판단·조작 실수", 1, "판단·조작"),
    ("Traffic Control Disregarded", "신호·표지 무시", "판단·조작 실수", 1, "판단·조작"),
    ("Turning Improperly", "부적절한 회전", "판단·조작 실수", 1, "판단·조작"),
    ("Driver Inexperience", "운전 미숙", "판단·조작 실수", 1, "판단·조작"),
    ("Reaction to Uninvolved Vehicle", "다른 차량에 대한 반응", "판단·조작 실수", 1, "판단·조작"),
    ("Reaction to Other Uninvolved Vehicle", "다른 차량에 대한 반응", "판단·조작 실수", 1, "판단·조작"),
    ("Following Too Closely", "안전거리 미확보", "안전거리 미확보", 1, "판단·조작"),
    ("Unsafe Lane Changing", "무리한 차로 변경", "차로 변경·통행 위반", 1, "판단·조작"),
    ("Passing or Lane Usage Improper", "부적절한 추월·차로 이용", "차로 변경·통행 위반", 1, "판단·조작"),
    ("Passing Too Closely", "근접 추월", "차로 변경·통행 위반", 1, "판단·조작"),
    ("Failure to Keep Right", "우측 통행 위반", "차로 변경·통행 위반", 1, "판단·조작"),
    ("Unsafe Speed", "과속", "과속·난폭 운전", 1, "판단·조작"),
    ("Aggressive Driving/Road Rage", "난폭 운전", "과속·난폭 운전", 1, "판단·조작"),
    ("Backing Unsafely", "부주의한 후진", "후진", 1, "판단·조작"),
    ("Alcohol Involvement", "음주", "음주·약물·졸음·건강", 1, "운전불능"),
    ("Drugs (illegal)", "약물(불법)", "음주·약물·졸음·건강", 1, "운전불능"),
    ("Drugs (Illegal)", "약물(불법)", "음주·약물·졸음·건강", 1, "운전불능"),
    ("Prescription Medication", "처방약 복용", "음주·약물·졸음·건강", 1, "운전불능"),
    ("Fell Asleep", "졸음(잠듦)", "음주·약물·졸음·건강", 1, "운전불능"),
    ("Fatigued/Drowsy", "피로·졸음", "음주·약물·졸음·건강", 1, "운전불능"),
    ("Lost Consciousness", "의식 상실", "음주·약물·졸음·건강", 1, "운전불능"),
    ("Illnes", "운전 중 질병", "음주·약물·졸음·건강", 1, "운전불능"),
    ("Illness", "운전 중 질병", "음주·약물·졸음·건강", 1, "운전불능"),
    ("Physical Disability", "신체 장애", "음주·약물·졸음·건강", 1, "운전불능"),
    ("Brakes Defective", "브레이크 결함", "차량 결함", 0, "해당 없음"),
    ("Steering Failure", "조향 장치 고장", "차량 결함", 0, "해당 없음"),
    ("Tire Failure/Inadequate", "타이어 결함", "차량 결함", 0, "해당 없음"),
    ("Accelerator Defective", "가속 장치 결함", "차량 결함", 0, "해당 없음"),
    ("Headlights Defective", "전조등 결함", "차량 결함", 0, "해당 없음"),
    ("Other Lighting Defects", "기타 등화 결함", "차량 결함", 0, "해당 없음"),
    ("Tow Hitch Defective", "견인 장치 결함", "차량 결함", 0, "해당 없음"),
    ("Windshield Inadequate", "앞유리 불량", "차량 결함", 0, "해당 없음"),
    ("Tinted Windows", "짙은 선팅", "차량 결함", 0, "해당 없음"),
    ("Oversized Vehicle", "대형 차량", "차량 결함", 0, "해당 없음"),
    ("Driverless/Runaway Vehicle", "운전자 없는 차량 이동", "차량 결함", 0, "해당 없음"),
    ("Vehicle Vandalism", "차량 파손 행위", "차량 결함", 0, "해당 없음"),
    ("Pavement Slippery", "노면 미끄러움", "도로·환경", 0, "해당 없음"),
    ("Pavement Defective", "노면 파손", "도로·환경", 0, "해당 없음"),
    ("Obstruction/Debris", "장애물·낙하물", "도로·환경", 0, "해당 없음"),
    ("Traffic Control Device Improper/Non-Working", "신호기 고장·부적절", "도로·환경", 0, "해당 없음"),
    ("Lane Marking Improper/Inadequate", "차선 표시 불량", "도로·환경", 0, "해당 없음"),
    ("Shoulders Defective/Improper", "갓길 불량", "도로·환경", 0, "해당 없음"),
    ("Animals Action", "동물 출현", "도로·환경", 0, "해당 없음"),
    ("Pedestrian/Bicyclist/Other Pedestrian Error/Confusion", "보행자·자전거 이용자 실수", "보행자·자전거 측 요인", 0, "해당 없음"),
    ("Other Vehicular", "기타 차량 요인", "기타·미상", 0, "해당 없음"),
    ("Unspecified", "미상", "기타·미상", 0, "해당 없음"),
]

# 원인 코드 → (ADAS 기능, 사고 감소율, 부상 사고 감소율)   출처: IIHS·HLDI, Real-world benefits of crash avoidance technologies (2023.7)
ADAS = {
    "Following Too Closely": ("자동긴급제동(AEB)", 0.50, 0.56),
    "Unsafe Lane Changing": ("후측방 경고(BSD)", 0.14, 0.23),
    "Passing Too Closely": ("후측방 경고(BSD)", 0.14, 0.23),
    "Passing or Lane Usage Improper": ("차로 이탈 경고(LDW)", 0.11, 0.21),
    "Failure to Keep Right": ("차로 이탈 경고(LDW)", 0.11, 0.21),
    "Backing Unsafely": ("후방 자동제동", 0.78, 0.78),   # 부상 감소율은 공개값이 없어 사고 감소율과 같다고 가정
}
PED_AEB = ("보행자 감지 AEB", 0.27, 0.30)

GROUP_ORDER = ["주의 분산·인지 오류", "판단·조작 실수", "안전거리 미확보", "차로 변경·통행 위반", "과속·난폭 운전",
               "후진", "음주·약물·졸음·건강", "차량 결함", "도로·환경", "보행자·자전거 측 요인", "기타·미상"]


def build_dim_factor(all_codes):
    dim = pd.DataFrame(FACTORS, columns=["factor", "factor_ko", "factor_group", "human_error", "iihs_type"])
    # 데이터에 실제로 있는 표기만 남긴다 (대소문자만 다른 코드는 MySQL에서 같은 키가 되므로 하나로)
    dim = dim[dim["factor"].isin(all_codes)].copy()
    dim = dim.drop_duplicates("factor")
    # 데이터에 있는데 사전에 없는 코드(숫자만 있는 오입력 등)는 기타·미상으로
    extra = sorted(set(all_codes) - set(dim["factor"]))
    if extra:
        print("사전에 없는 코드 → 기타·미상:", extra)
        dim = pd.concat([dim, pd.DataFrame({"factor": extra, "factor_ko": "기타(코드 오류)", "factor_group": "기타·미상",
                                           "human_error": 0, "iihs_type": "해당 없음"})], ignore_index=True)
    dim["av_preventable"] = dim["iihs_type"].isin(["인지", "운전불능"]).astype(int)
    dim["adas_tech"] = dim["factor"].map(lambda f: ADAS.get(f, ("", 0, 0))[0])
    dim["adas_eff_crash"] = dim["factor"].map(lambda f: ADAS.get(f, ("", 0, 0))[1])
    dim["adas_eff_injury"] = dim["factor"].map(lambda f: ADAS.get(f, ("", 0, 0))[2])
    dim["group_order"] = dim["factor_group"].map({g: i + 1 for i, g in enumerate(GROUP_ORDER)})
    return dim


def vehicle_group(v):
    v = str(v).strip().lower()
    if v in ("", "nan", "unknown", "unk"):
        return "미상"
    if v == "sedan" or v in ("4 dr sedan", "2 dr sedan", "convertible"):
        return "승용(세단)"
    if "sport utility" in v or v == "suv":
        return "SUV"
    if "taxi" in v or v in ("livery vehicle",):
        return "택시"
    if "pick" in v or v == "pk":
        return "픽업"
    if "bus" in v:
        return "버스"
    if v in ("bike", "bicycle") or "e-bike" in v or "scooter" in v or v in ("e-sco", "e-bik"):
        return "자전거·PM"
    if "motor" in v or "moped" in v or v in ("minibike",):
        return "이륜차"
    if "ambul" in v or "fire" in v or "fdny" in v:
        return "긴급차량"
    if "van" in v:
        return "밴"
    if any(k in v for k in ("truck", "tractor", "dump", "flat bed", "garbage", "refuse", "tow", "carry all", "box", "tank", "concrete", "semi")):
        return "트럭"
    return "기타"


def main():
    monthly = pd.read_csv(RAW / "nyc_monthly.csv")
    fy = pd.read_csv(RAW / "nyc_factor_year.csv")
    hdb = pd.read_csv(RAW / "nyc_hour_dow_borough.csv")
    crash = pd.read_csv(RAW / "nyc_crash_sample_2022_2025.csv")

    # 대소문자만 다른 원인 코드는 하나로 통일 ('Cell Phone (hand-Held)' / 'Cell Phone (hand-held)' 등)
    canon = {}
    for code in pd.concat([fy["factor"], crash["factor1"]]).value_counts().index:
        canon.setdefault(code.lower(), code)
    fy["factor"] = fy["factor"].map(lambda c: canon[c.lower()])
    crash["factor1"] = crash["factor1"].map(lambda c: canon[c.lower()])
    fy = fy.groupby(["factor", "year", "ped_involved"], as_index=False)[["crashes", "injury_crashes", "injured", "killed"]].sum()
    codes = set(fy["factor"]) | set(crash["factor1"])
    dim = build_dim_factor(codes)
    dim.to_csv(OUT / "dim_factor.csv", index=False, encoding="utf-8-sig")
    print("dim_factor:", len(dim), "코드 /", dim["factor_group"].nunique(), "그룹")

    # 월별: 2026-06은 11일까지만 있어서 제외
    monthly = monthly[monthly["ym"] <= "2026-05"].copy()
    monthly["injury_rate"] = (monthly["injury_crashes"] / monthly["crashes"]).round(4)
    monthly.to_csv(OUT / "monthly.csv", index=False, encoding="utf-8-sig")
    print("monthly:", monthly["ym"].min(), "~", monthly["ym"].max(), len(monthly), "개월")

    fy["ped_involved"] = fy["ped_involved"].astype(str).str.lower().eq("true").astype(int)
    fy = fy.merge(dim[["factor", "factor_ko", "factor_group", "human_error", "iihs_type", "av_preventable"]],
                  on="factor", how="left")
    fy.to_csv(OUT / "factor_year.csv", index=False, encoding="utf-8-sig")

    dow_ko = {1: "일", 2: "월", 3: "화", 4: "수", 5: "목", 6: "금", 7: "토"}
    hdb["dow_ko"] = hdb["dow"].map(dow_ko)
    hdb.to_csv(OUT / "hour_dow_borough.csv", index=False, encoding="utf-8-sig")

    # 사고 단위 표본 → 머신러닝 입력
    c = crash.copy()
    c["ts"] = pd.to_datetime(c["ts"])
    c["year"] = c["ts"].dt.year
    c["month"] = c["ts"].dt.month
    c["hour"] = c["ts"].dt.hour
    c["dow"] = c["ts"].dt.dayofweek          # 0=월
    c["weekend"] = (c["dow"] >= 5).astype(int)
    c["night"] = c["hour"].isin([22, 23, 0, 1, 2, 3, 4, 5]).astype(int)
    c = c.merge(dim[["factor", "factor_group", "human_error", "iihs_type"]], left_on="factor1", right_on="factor", how="left")
    c = c.drop(columns="factor")
    c["vehicle1_group"] = c["vehicle1"].map(vehicle_group)
    c["vehicle2_group"] = c["vehicle2"].map(vehicle_group).where(c["vehicle2"].notna(), "없음(단독)")
    c["two_wheeler"] = (c[["vehicle1_group", "vehicle2_group"]].isin(["이륜차", "자전거·PM"]).any(axis=1)).astype(int)
    c["n_vehicles"] = c["n_vehicles"].clip(upper=4)
    c["has_location"] = c["lat"].notna().astype(int)
    c["injury"] = ((c["injured"].fillna(0) + c["killed"].fillna(0)) > 0).astype(int)
    keep = ["unique_key", "ts", "year", "month", "hour", "dow", "weekend", "night", "borough", "lat", "lon",
            "factor1", "factor_group", "human_error", "iihs_type", "vehicle1", "vehicle1_group", "vehicle2_group",
            "two_wheeler", "n_vehicles", "has_location", "injured", "killed", "ped_hurt", "cyc_hurt", "injury"]
    c[keep].to_csv(OUT / "crash_ml.csv", index=False, encoding="utf-8-sig")
    print("crash_ml:", c.shape, "부상 발생 비율", round(c["injury"].mean(), 3))
    print(c["vehicle1_group"].value_counts().to_string())


if __name__ == "__main__":
    main()
