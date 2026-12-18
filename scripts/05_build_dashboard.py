"""브라우저용 HTML 대시보드 만들기 (Chart.js, 데이터는 파일 안에 포함)

출력: 뉴욕교통사고_자율주행_대시보드.html
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P, R = ROOT / "data" / "processed", ROOT / "results"


def build_data():
    m = pd.read_csv(P / "monthly.csv")
    m["year"] = m["ym"].str[:4].astype(int)
    y = m[(m.year >= 2013) & (m.year <= 2025)].groupby("year")[["crashes", "injury_crashes", "injured", "killed"]].sum()
    y["rate"] = (y["injury_crashes"] / y["crashes"] * 100).round(1)

    fy = pd.read_csv(P / "factor_year.csv")
    f25 = fy[fy.year == 2025].groupby("factor_group")[["crashes", "injury_crashes"]].sum()
    f25["rate"] = (f25["injury_crashes"] / f25["crashes"] * 100).round(1)
    dim = pd.read_csv(P / "dim_factor.csv").drop_duplicates("factor_group").set_index("factor_group")
    f25["human"] = dim["human_error"]
    f25 = f25.drop(index="기타·미상").sort_values("crashes", ascending=False)
    share = fy[fy.year.between(2016, 2025)].groupby("year").apply(
        lambda g: pd.Series({
            "human": (g.crashes * g.human_error).sum() / g.loc[g.factor_group != "기타·미상", "crashes"].sum() * 100,
            "av": g.loc[g.iihs_type.isin(["인지", "운전불능"]), "crashes"].sum() / g.loc[g.factor_group != "기타·미상", "crashes"].sum() * 100,
            "unknown": g.loc[g.factor_group == "기타·미상", "crashes"].sum() / g.crashes.sum() * 100}),
        include_groups=False).round(1)

    hdb = pd.read_csv(P / "hour_dow_borough.csv")
    h = hdb.groupby("hour")[["crashes", "injury_crashes"]].sum()
    h["rate"] = (h.injury_crashes / h.crashes * 100).round(1)
    days = ["월", "화", "수", "목", "금", "토", "일"]
    hd = hdb.groupby(["dow_ko", "hour"])[["crashes", "injury_crashes"]].sum()
    heat = [[int(hd.loc[(d, hr), "crashes"]) for hr in range(24)] for d in days]
    b = hdb[hdb.borough != "UNKNOWN"].groupby("borough")[["crashes", "injury_crashes", "killed"]].sum()
    b["rate"] = (b.injury_crashes / b.crashes * 100).round(1)
    b = b.sort_values("crashes", ascending=False)
    kor = {"BROOKLYN": "브루클린", "QUEENS": "퀸스", "MANHATTAN": "맨해튼", "BRONX": "브롱크스", "STATEN ISLAND": "스태튼아일랜드"}

    fc = pd.read_csv(R / "forecast_2026_2027.csv")
    hist = m[m.ym >= "2021-01"]
    sc = pd.read_csv(R / "scenario_2025.csv")
    tech = pd.read_csv(R / "scenario_by_tech.csv")
    met = pd.read_csv(R / "model_metrics.csv")
    imp = pd.read_csv(R / "shap_importance.csv").head(10)
    cat = pd.read_csv(R / "shap_by_category.csv")
    cat = cat[cat["변수"] == "사고 원인 그룹"].sort_values("평균 SHAP", ascending=False)
    scf = pd.read_csv(R / "scenario_forecast.csv")

    def fser(t, col):
        return fc[fc["대상"] == t][col].tolist()

    return {
        "kpi": {"crashes25": int(y.loc[2025, "crashes"]), "injured25": int(y.loc[2025, "injured"]),
                "killed25": int(y.loc[2025, "killed"]), "rate25": float(y.loc[2025, "rate"]),
                "crashes19": int(y.loc[2019, "crashes"]), "injured19": int(y.loc[2019, "injured"]),
                "rate19": float(y.loc[2019, "rate"]),
                "human": float(share.loc[2025, "human"]), "av": float(share.loc[2025, "av"]),
                "unknown": float(share.loc[2025, "unknown"]), "auc": float(met.set_index("모델").loc["XGBoost", "ROC-AUC"])},
        "yearly": {"labels": y.index.tolist(), "crashes": y.crashes.tolist(), "injured": y.injured.tolist(), "rate": y.rate.tolist()},
        "factor": {"labels": f25.index.tolist(), "crashes": f25.crashes.tolist(), "rate": f25.rate.tolist(),
                   "human": f25.human.astype(int).tolist()},
        "share": {"labels": share.index.tolist(), "human": share.human.tolist(), "av": share.av.tolist(), "unknown": share.unknown.tolist()},
        "hour": {"labels": h.index.tolist(), "crashes": h.crashes.tolist(), "rate": h.rate.tolist()},
        "heat": {"days": days, "values": heat},
        "borough": {"labels": [kor[x] for x in b.index], "crashes": b.crashes.tolist(), "rate": b.rate.tolist()},
        "forecast": {"hist_labels": hist.ym.tolist(), "hist_crashes": hist.crashes.tolist(), "hist_injured": hist.injured.tolist(),
                     "fc_labels": fc[fc["대상"] == "crashes"].ym.tolist(),
                     "crashes": fser("crashes", "예측"), "crashes_lo": fser("crashes", "하한"), "crashes_hi": fser("crashes", "상한"),
                     "injured": fser("injured", "예측"), "injured_lo": fser("injured", "하한"), "injured_hi": fser("injured", "상한")},
        "scenario": {"labels": sc["시나리오"].tolist(), "crash": sc["감소율(%) 사고"].tolist(), "injured": sc["감소율(%) 부상자"].tolist(),
                     "n_crash": sc["감소 사고"].tolist(), "n_injured": sc["감소 부상자"].tolist(), "n_killed": sc["감소 사망자"].tolist()},
        "scf": scf.to_dict(orient="records"),
        "tech": tech.to_dict(orient="records"),
        "metrics": met.to_dict(orient="records"),
        "imp": {"labels": imp["변수"].tolist(), "values": imp["비중(%)"].tolist()},
        "cat": {"labels": cat["범주"].tolist(), "values": cat["평균 SHAP"].round(3).tolist()},
    }


HTML = r"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>뉴욕시 교통사고 × 자율주행 대시보드</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.js"></script>
<style>
  :root { --ink:#1d2433; --sub:#5b6474; --line:#e3e6ec; --bg:#f6f7f9; --card:#fff;
          --c1:#2f6fb3; --c2:#e0622c; --c3:#7a8494; --c4:#3c9a6b; }
  * { box-sizing:border-box; }
  body { margin:0; font-family:"Pretendard","Noto Sans KR","Malgun Gothic",sans-serif; color:var(--ink); background:var(--bg); }
  header { background:#16233a; color:#fff; padding:22px 32px 0; }
  header h1 { margin:0 0 4px; font-size:22px; }
  header p { margin:0 0 16px; color:#b9c3d6; font-size:13px; }
  nav { display:flex; gap:4px; }
  nav button { border:0; background:transparent; color:#b9c3d6; padding:10px 16px; font-size:14px; cursor:pointer; border-radius:8px 8px 0 0; }
  nav button.on { background:var(--bg); color:var(--ink); font-weight:600; }
  main { padding:24px 32px 40px; max-width:1280px; margin:0 auto; }
  .page { display:none; } .page.on { display:block; }
  .kpis { display:grid; grid-template-columns:repeat(4,1fr); gap:14px; margin-bottom:16px; }
  .kpi { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:16px 18px; }
  .kpi .l { color:var(--sub); font-size:12px; } .kpi .v { font-size:26px; font-weight:700; margin-top:6px; }
  .kpi .s { color:var(--sub); font-size:12px; margin-top:4px; }
  .grid { display:grid; grid-template-columns:1fr 1fr; gap:16px; }
  .card { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:16px 18px; }
  .card h3 { margin:0 0 4px; font-size:15px; } .card .d { color:var(--sub); font-size:12px; margin-bottom:10px; }
  .wide { grid-column:1 / -1; }
  .note { background:#fff8ec; border:1px solid #f3dfb8; border-radius:10px; padding:12px 14px; font-size:13px; color:#5c4a24; margin-top:16px; line-height:1.6; }
  table { width:100%; border-collapse:collapse; font-size:13px; }
  th, td { padding:7px 8px; border-bottom:1px solid var(--line); text-align:right; }
  th:first-child, td:first-child { text-align:left; } th { color:var(--sub); font-weight:600; }
  .heat { display:grid; grid-template-columns:28px repeat(24,1fr); gap:2px; font-size:10px; }
  .heat div { height:24px; display:flex; align-items:center; justify-content:center; border-radius:3px; }
  canvas { max-height:300px; }
  footer { color:var(--sub); font-size:12px; text-align:center; padding:0 0 30px; }
  @media (max-width:900px) { .kpis { grid-template-columns:1fr 1fr; } .grid { grid-template-columns:1fr; } }
</style>
</head>
<body>
<header>
  <h1>뉴욕시 교통사고 데이터로 본 자율주행·ADAS의 사고 감소 잠재력</h1>
  <p>NYPD Motor Vehicle Collisions 2012.07 ~ 2026.06 (BigQuery 공개 데이터) · 개인 프로젝트 · 방주성</p>
  <nav id="nav">
    <button class="on" data-p="p1">현황</button>
    <button data-p="p2">사고 원인</button>
    <button data-p="p3">언제·어디서</button>
    <button data-p="p4">부상 위험 모델</button>
    <button data-p="p5">예측·시나리오</button>
  </nav>
</header>
<main>
  <section class="page on" id="p1">
    <div class="kpis" id="k1"></div>
    <div class="grid">
      <div class="card wide"><h3>연도별 사고 건수와 부상자</h3><div class="d">사고는 2019년보다 60% 줄었지만 부상자는 19%만 줄었다</div><canvas id="cYear"></canvas></div>
    </div>
  </section>
  <section class="page" id="p2">
    <div class="kpis" id="k2"></div>
    <div class="grid">
      <div class="card"><h3>원인 그룹별 사고 건수 (2025, 미상 제외)</h3><div class="d">주황 = 운전자 요인</div><canvas id="cFactor"></canvas></div>
      <div class="card"><h3>원인 그룹별 부상 사고 비율 (%)</h3><div class="d">보행자·자전거 측 요인, 판단·조작 실수가 가장 위험</div><canvas id="cFactorRate"></canvas></div>
      <div class="card wide"><h3>원인 구성 추이 (2016 ~ 2025)</h3><div class="d">운전자 요인·인지/운전불능은 원인이 기록된 사고 대비, 미상은 전체 대비</div><canvas id="cShare"></canvas></div>
    </div>
  </section>
  <section class="page" id="p3">
    <div class="grid">
      <div class="card wide"><h3>시간대별 사고 건수와 부상 사고 비율 (2022 ~ 2025)</h3><div class="d">사고는 오후 5시, 부상 비율은 저녁 7시 전후가 가장 높다</div><canvas id="cHour"></canvas></div>
      <div class="card wide"><h3>요일 × 시간 사고 건수</h3><div class="d">숫자는 4년 합계 사고 건수(천 건), 색이 진할수록 많다</div><div class="heat" id="heat"></div></div>
      <div class="card wide"><h3>자치구별 사고 건수와 부상 사고 비율</h3><div class="d">자치구가 기록되지 않은 사고(29%)는 제외</div><canvas id="cBorough"></canvas></div>
    </div>
  </section>
  <section class="page" id="p4">
    <div class="grid">
      <div class="card"><h3>모델 성능 (2025년 평가)</h3><div class="d">2022 ~ 2024 학습, 2025 평가 · 표본 23,433건</div><table id="tMetric"></table></div>
      <div class="card"><h3>변수 중요도 (SHAP)</h3><div class="d">평균 |SHAP| 비중(%), 원-핫 변수는 원래 변수로 합산</div><canvas id="cImp"></canvas></div>
      <div class="card wide"><h3>원인 그룹별 평균 SHAP</h3><div class="d">+ 이면 그 원인일 때 부상 위험이 올라간다</div><canvas id="cCat"></canvas></div>
    </div>
  </section>
  <section class="page" id="p5">
    <div class="grid">
      <div class="card"><h3>월별 사고 건수 예측</h3><div class="d">추세·계절 회귀, 2026.06 ~ 2027.05</div><canvas id="cFcC"></canvas></div>
      <div class="card"><h3>월별 부상자 예측</h3><div class="d">지수평활(ETS), 2026.06 ~ 2027.05</div><canvas id="cFcI"></canvas></div>
      <div class="card"><h3>시나리오별 감소율 (2025년 기준)</h3><div class="d">사고 / 부상자</div><canvas id="cSc"></canvas></div>
      <div class="card"><h3>ADAS 기능별 기대 효과 (B 시나리오)</h3><div class="d">IIHS·HLDI 실도로 효과 적용</div><table id="tTech"></table></div>
      <div class="card wide"><h3>앞으로 12개월에 적용하면</h3><table id="tScf"></table>
        <div class="note">원인 코드의 30%가 '미상'이라 시나리오에서 빠진다. ADAS 효과는 미국 전체 신고 사고 기준이고, C는 자율주행차가 판단은 사람처럼 한다는 보수적인 가정이다. 정책 효과를 단정하는 값이 아니라 규모를 가늠하기 위한 추정이다.</div>
      </div>
    </div>
  </section>
</main>
<footer>데이터: bigquery-public-data.new_york_mv_collisions · ADAS 효과: IIHS·HLDI (2023) · 자율주행 가정: Mueller et al., IIHS (2020)</footer>
<script>
const D = __DATA__;
const C = { blue:"#2f6fb3", orange:"#e0622c", gray:"#9aa3b2", green:"#3c9a6b", purple:"#7b6bb0", light:"#c9d6ea" };
const fmt = n => Number(n).toLocaleString("ko-KR");
Chart.defaults.font.family = '"Pretendard","Noto Sans KR","Malgun Gothic",sans-serif';
Chart.defaults.color = "#5b6474";
Chart.defaults.plugins.legend.labels.boxWidth = 12;

function kpis(id, items) {
  document.getElementById(id).innerHTML = items.map(([l, v, s]) =>
    `<div class="kpi"><div class="l">${l}</div><div class="v">${v}</div><div class="s">${s}</div></div>`).join("");
}
const K = D.kpi;
kpis("k1", [["2025년 사고", fmt(K.crashes25) + "건", "2019년 " + fmt(K.crashes19) + "건"],
            ["2025년 부상자", fmt(K.injured25) + "명", "2019년 " + fmt(K.injured19) + "명"],
            ["2025년 사망자", fmt(K.killed25) + "명", "보행자·자전거·운전자 합계"],
            ["부상 사고 비율", K.rate25 + "%", "2019년 " + K.rate19 + "%"]]);
kpis("k2", [["운전자 요인", K.human + "%", "원인이 기록된 사고 중 (2025)"],
            ["인지 오류·운전불능", K.av + "%", "자율주행이 막을 수 있는 유형 (IIHS 기준)"],
            ["원인 미상", K.unknown + "%", "전체 사고 중"],
            ["부상 위험 모델", "AUC " + K.auc, "XGBoost, 2025년 평가"]]);

const made = {};
function once(id, fn) { if (!made[id]) { made[id] = true; fn(); } }
function draw(p) {
  if (p === "p1") once(p, () => {
    new Chart(cYear, { data: { labels: D.yearly.labels, datasets: [
      { type: "bar", order: 1, label: "사고 건수", data: D.yearly.crashes, backgroundColor: C.light, yAxisID: "y" },
      { type: "line", order: 0, label: "부상자", data: D.yearly.injured, borderColor: C.orange, backgroundColor: C.orange, yAxisID: "y" },
      { type: "line", order: 0, label: "부상 사고 비율(%)", data: D.yearly.rate, borderColor: C.green, borderDash: [5, 4], yAxisID: "y2" } ] },
      options: { scales: { y: { ticks: { callback: v => fmt(v) } }, y2: { position: "right", min: 0, max: 60, grid: { display: false } } } } });
  });
  if (p === "p2") once(p, () => {
    const col = D.factor.human.map(h => h ? C.orange : C.gray);
    new Chart(cFactor, { type: "bar", data: { labels: D.factor.labels, datasets: [{ data: D.factor.crashes, backgroundColor: col }] },
      options: { indexAxis: "y", plugins: { legend: { display: false } } } });
    new Chart(cFactorRate, { type: "bar", data: { labels: D.factor.labels, datasets: [{ data: D.factor.rate, backgroundColor: col }] },
      options: { indexAxis: "y", plugins: { legend: { display: false } }, scales: { x: { max: 100 } } } });
    new Chart(cShare, { type: "line", data: { labels: D.share.labels, datasets: [
      { label: "운전자 요인", data: D.share.human, borderColor: C.orange },
      { label: "인지 오류·운전불능", data: D.share.av, borderColor: C.blue },
      { label: "원인 미상", data: D.share.unknown, borderColor: C.gray, borderDash: [5, 4] } ] },
      options: { scales: { y: { min: 0, max: 100 } } } });
  });
  if (p === "p3") once(p, () => {
    new Chart(cHour, { data: { labels: D.hour.labels.map(h => h + "시"), datasets: [
      { type: "bar", order: 1, label: "사고 건수", data: D.hour.crashes, backgroundColor: C.light, yAxisID: "y" },
      { type: "line", order: 0, label: "부상 사고 비율(%)", data: D.hour.rate, borderColor: C.orange, yAxisID: "y2" } ] },
      options: { scales: { y2: { position: "right", min: 30, max: 50, grid: { display: false } } } } });
    const vals = D.heat.values.flat(), mx = Math.max(...vals), mn = Math.min(...vals);
    let html = "<div></div>" + Array.from({ length: 24 }, (_, i) => `<div>${i}</div>`).join("");
    D.heat.days.forEach((d, r) => {
      html += `<div>${d}</div>` + D.heat.values[r].map(v => {
        const t = (v - mn) / (mx - mn), a = (0.08 + 0.92 * t).toFixed(2);
        return `<div title="${d} ${fmt(v)}건" style="background:rgba(47,111,179,${a});color:${t > 0.55 ? "#fff" : "#1d2433"}">${(v / 1000).toFixed(1)}</div>`;
      }).join("");
    });
    heat.innerHTML = html;
    new Chart(cBorough, { data: { labels: D.borough.labels, datasets: [
      { type: "bar", order: 1, label: "사고 건수 (4년)", data: D.borough.crashes, backgroundColor: C.blue, yAxisID: "y" },
      { type: "line", order: 0, label: "부상 사고 비율(%)", data: D.borough.rate, borderColor: C.orange, yAxisID: "y2" } ] },
      options: { scales: { y2: { position: "right", min: 30, max: 50, grid: { display: false } } } } });
  });
  if (p === "p4") once(p, () => {
    tMetric.innerHTML = "<tr><th>모델</th><th>ROC-AUC</th><th>PR-AUC</th><th>정확도</th><th>F1</th></tr>" +
      D.metrics.map(r => `<tr><td>${r["모델"]}</td><td>${r["ROC-AUC"].toFixed(3)}</td><td>${r["PR-AUC"].toFixed(3)}</td><td>${r["정확도"].toFixed(3)}</td><td>${r["F1"].toFixed(3)}</td></tr>`).join("");
    new Chart(cImp, { type: "bar", data: { labels: D.imp.labels, datasets: [{ data: D.imp.values, backgroundColor: C.orange }] },
      options: { indexAxis: "y", plugins: { legend: { display: false } } } });
    new Chart(cCat, { type: "bar", data: { labels: D.cat.labels, datasets: [{ data: D.cat.values,
      backgroundColor: D.cat.values.map(v => v > 0 ? C.orange : C.blue) }] },
      options: { plugins: { legend: { display: false } } } });
  });
  if (p === "p5") once(p, () => {
    const F = D.forecast, labels = F.hist_labels.concat(F.fc_labels), pad = Array(F.hist_labels.length).fill(null);
    function fcChart(el, hist, mid, lo, hi, color) {
      new Chart(el, { type: "line", data: { labels, datasets: [
        { label: "실제", data: hist, borderColor: "#1d2433", pointRadius: 0, borderWidth: 1.5 },
        { label: "예측", data: pad.concat(mid), borderColor: color, pointRadius: 0, borderWidth: 2 },
        { label: "하한", data: pad.concat(lo), borderColor: "transparent", pointRadius: 0, fill: false },
        { label: "95% 범위", data: pad.concat(hi), borderColor: "transparent", backgroundColor: color + "33", pointRadius: 0, fill: "-1" } ] },
        options: { plugins: { legend: { labels: { filter: i => i.text !== "하한" } } }, scales: { x: { ticks: { maxTicksLimit: 8 } } } } });
    }
    fcChart(cFcC, F.hist_crashes, F.crashes, F.crashes_lo, F.crashes_hi, "#e0622c");
    fcChart(cFcI, F.hist_injured, F.injured, F.injured_lo, F.injured_hi, "#2f6fb3");
    new Chart(cSc, { type: "bar", data: { labels: D.scenario.labels, datasets: [
      { label: "사고 감소율(%)", data: D.scenario.crash, backgroundColor: C.blue },
      { label: "부상자 감소율(%)", data: D.scenario.injured, backgroundColor: C.orange } ] },
      options: { indexAxis: "y" } });
    tTech.innerHTML = "<tr><th>기능</th><th>대상 사고</th><th>감소 사고</th><th>감소 부상자</th></tr>" +
      D.tech.map(r => `<tr><td>${r.adas_tech}</td><td>${fmt(r["대상 사고"])}</td><td>${fmt(r["감소 사고"])}</td><td>${fmt(r["감소 부상자"])}</td></tr>`).join("");
    tScf.innerHTML = "<tr><th>시나리오</th><th>사고 감소율</th><th>부상자 감소율</th><th>예측 사고(12개월)</th><th>예측 부상자(12개월)</th></tr>" +
      D.scf.map(r => `<tr><td>${r["시나리오"]}</td><td>${r["감소율(%) 사고"]}%</td><td>${r["감소율(%) 부상자"]}%</td><td>${fmt(r["예측 사고(12개월)"])}</td><td>${fmt(r["예측 부상자(12개월)"])}</td></tr>`).join("");
  });
}
document.querySelectorAll("#nav button").forEach(b => b.onclick = () => {
  document.querySelectorAll("#nav button, .page").forEach(e => e.classList.remove("on"));
  b.classList.add("on"); document.getElementById(b.dataset.p).classList.add("on"); draw(b.dataset.p);
});
draw("p1");
</script>
</body>
</html>
"""


def main():
    data = build_data()
    out = ROOT / "뉴욕교통사고_자율주행_대시보드.html"
    out.write_text(HTML.replace("__DATA__", json.dumps(data, ensure_ascii=False)), encoding="utf-8")
    print(out.name, f"{out.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
