// 분석 보고서(docx) 만들기 — docx 패키지 사용
// 실행: node scripts/06_build_report.js <출력 경로.docx>
// PDF는 LibreOffice로 변환 (scripts/06_report_to_pdf.sh)
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, AlignmentType, HeadingLevel,
  WidthType, BorderStyle, ShadingType, PageBreak, Footer, Header, PageNumber, LevelFormat,
} = require("docx");

const ROOT = path.resolve(__dirname, "..");
const OUT = process.argv[2] || path.join(ROOT, "뉴욕교통사고_자율주행_보고서.docx");
const FONT = process.env.REPORT_FONT || "Malgun Gothic";
const W = 9360; // 본문 폭 (A4, 좌우 여백 1인치) — 실제 A4 폭은 11906, 여백 1273씩

const readCsv = (f) => {
  const lines = fs.readFileSync(path.join(ROOT, f), "utf8").replace(/^\uFEFF/, "").trim().split(/\r?\n/);
  const head = lines[0].split(",");
  return lines.slice(1).map((l) => Object.fromEntries(l.split(",").map((v, i) => [head[i], v])));
};

const t = (text, opts = {}) => new TextRun({ text, font: FONT, ...opts });
const P = (text, opts = {}) => new Paragraph({ spacing: { after: 120, line: 300 }, ...opts,
  children: Array.isArray(text) ? text : [t(text)] });
const H1 = (text, brk = false) => new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: brk, children: [t(text)] });
const H2 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [t(text)] });
const bullet = (text) => new Paragraph({ numbering: { reference: "dot", level: 0 }, spacing: { after: 80, line: 290 },
  children: Array.isArray(text) ? text : [t(text)] });
const caption = (text) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 },
  children: [t(text, { size: 18, color: "5B6474" })] });

function img(file, widthPx, cap) {
  const buf = fs.readFileSync(path.join(ROOT, "figures", file));
  const w0 = buf.readUInt32BE(16), h0 = buf.readUInt32BE(20);
  const height = Math.round(widthPx * h0 / w0);
  const out = [new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 },
    children: [new ImageRun({ type: "png", data: buf, transformation: { width: widthPx, height },
      altText: { title: cap, description: cap, name: file } })] })];
  if (cap) out.push(caption(cap));
  return out;
}

const border = { style: BorderStyle.SINGLE, size: 4, color: "D5D9E0" };
const borders = { top: border, bottom: border, left: border, right: border };
function table(head, rows, widths, align) {
  const cell = (v, i, isHead) => new TableCell({
    borders, width: { size: widths[i], type: WidthType.DXA },
    shading: isHead ? { fill: "EEF2F7", type: ShadingType.CLEAR, color: "auto" } : undefined,
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    children: [new Paragraph({ alignment: (align && align[i]) || (i === 0 ? AlignmentType.LEFT : AlignmentType.RIGHT),
      children: [t(String(v), { size: 18, bold: isHead })] })],
  });
  return new Table({
    width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA }, columnWidths: widths,
    rows: [new TableRow({ tableHeader: true, children: head.map((h, i) => cell(h, i, true)) }),
      ...rows.map((r) => new TableRow({ children: r.map((v, i) => cell(v, i, false)) }))],
  });
}
const gap = () => new Paragraph({ spacing: { after: 120 }, children: [] });
const n = (v) => Number(v).toLocaleString("en-US");

// ── 데이터
const metrics = readCsv("results/model_metrics.csv");
const bt = readCsv("results/forecast_backtest.csv");
const sc = readCsv("results/scenario_2025.csv");
const scf = readCsv("results/scenario_forecast.csv");
const tech = readCsv("results/scenario_by_tech.csv");
const imp = readCsv("results/shap_importance.csv");

// ── 표지
const cover = [
  new Paragraph({ spacing: { before: 2600, after: 200 }, children: [t("개인 프로젝트 분석 보고서", { size: 24, color: "5B6474" })] }),
  new Paragraph({ spacing: { after: 160 }, children: [t("뉴욕시 교통사고 데이터로 본", { size: 44, bold: true })] }),
  new Paragraph({ spacing: { after: 500 }, children: [t("자율주행·ADAS의 사고 감소 잠재력", { size: 44, bold: true })] }),
  P([t("NYPD 교통사고 신고 데이터 2012.07 ~ 2026.06 (약 227만 건)", { size: 22 })]),
  P([t("BigQuery · Python · MySQL · XGBoost · SHAP · 시계열 예측 · Power BI", { size: 22, color: "5B6474" })]),
  new Paragraph({ spacing: { before: 1800 }, children: [t("작성자  방주성", { size: 22 })] }),
  P([t("작성일  2026년 12월 18일", { size: 22 })]),
  P([t("과정  K-Move 일본 빅데이터 분석 기반 AI 알고리즘 개발자 연수과정", { size: 22 })]),
  new Paragraph({ children: [new PageBreak()] }),
];

// ── 요약
const summary = [
  H1("요약", true),
  P("자율주행과 운전자 보조 기능(ADAS)은 '사고의 대부분은 사람 실수'라는 전제 위에서 기대를 받는다. 이 프로젝트는 뉴욕시 경찰(NYPD)의 교통사고 신고 데이터로 그 전제를 확인하고, 현재 기술이 실제로 막을 수 있는 사고가 얼마나 되는지 숫자로 가늠해 보았다."),
  bullet([t("사고는 줄고 심각도는 올랐다. ", { bold: true }), t("2025년 사고는 85,546건으로 2019년보다 60% 줄었지만 부상자는 19%만 줄어, 부상으로 이어지는 사고 비율이 21.5%에서 43.7%로 두 배가 됐다.")]),
  bullet([t("원인이 기록된 사고의 94%가 운전자 요인이다. ", { bold: true }), t("다만 자율주행차가 '더 잘 보고 졸지 않는' 것만으로 막을 수 있는 인지 오류·운전불능은 그중 42% 수준이고, 53%는 양보 위반·무리한 차로 변경 같은 판단·조작 실수였다.")]),
  bullet([t("부상 위험을 가장 크게 가르는 것은 이륜차·PM 여부와 사고 원인이다. ", { bold: true }), t("XGBoost 모델(2025년 평가 ROC-AUC 0.718)의 SHAP 분석에서 두 변수가 중요도의 45%를 차지했다.")]),
  bullet([t("앞으로 12개월(2026.06 ~ 2027.05) 사고는 약 79,900건(-6.7%), 부상자는 약 50,100명(+0.6%)으로 예측된다. ", { bold: true }), t("사고는 줄어도 부상자는 줄지 않는 흐름이 이어진다.")]),
  bullet([t("현재 ADAS를 모든 차에 달아도 사고는 8.8%, 부상자는 11.2% 줄어드는 데 그친다. ", { bold: true }), t("IIHS 기준 자율주행 가정에서는 사고 29.1%, 부상자 30.1%가 줄어 IIHS 연구의 '약 3분의 1'과 비슷했다.")]),
];

// ── 1. 배경과 목적
const s1 = [
  H1("1. 분석 배경과 목적", true),
  P("미국 도로교통안전국(NHTSA)은 '사고의 94%는 운전자 요인'이라는 통계를 오래 사용해 왔고, 자율주행 업계는 이 숫자를 근거로 사고가 크게 줄 것이라고 말해 왔다. 반면 미국 고속도로안전보험협회(IIHS)는 2020년 연구에서 자율주행차가 사람처럼 판단한다면 막을 수 있는 사고는 3분의 1 정도라고 반박했다."),
  P("이 프로젝트는 두 주장을 공개 데이터로 직접 확인해 보는 것에서 출발했다. 질문은 네 가지다."),
  bullet("뉴욕시 교통사고에서 사람 실수는 어느 정도이고, 어떤 종류의 실수인가?"),
  bullet("사고가 났을 때 사람이 다치는 사고가 될지는 무엇에 좌우되는가? (머신러닝 + SHAP)"),
  bullet("앞으로 12개월 사고와 부상자는 어떻게 될까? (월별 시계열 예측)"),
  bullet("ADAS와 자율주행이 보급되면 사고·부상이 얼마나 줄 수 있는가? (시나리오)"),
];

// ── 2. 데이터
const s2 = [
  H1("2. 데이터 수집과 전처리"),
  H2("2.1 데이터"),
  table(["항목", "내용"], [
    ["원본", "NYPD Motor Vehicle Collisions (bigquery-public-data.new_york_mv_collisions)"],
    ["기간·규모", "2012.07.01 ~ 2026.06.11, 2,269,187건 (분석은 2026.05까지 완결 월)"],
    ["주요 컬럼", "일시, 자치구, 위경도, 차량별 원인(최대 5대), 차종, 부상·사망자(보행자/자전거/운전자)"],
    ["수집 방식", "BigQuery에서 집계 후 결과만 CSV로 수집 (쿼리 4개, sql/bigquery)"],
    ["ML 표본", "2022 ~ 2025년 사고 중 unique_key 해시 1/16 고정 추출 23,433건"],
  ], [1900, 7460], [AlignmentType.LEFT, AlignmentType.LEFT]),
  gap(),
  H2("2.2 전처리"),
  bullet([t("원인 코드 사전: ", { bold: true }), t("1번 차량 원인 코드 64개(대소문자만 다른 코드 통합, 숫자 오입력은 '기타')를 11개 그룹으로 묶고, 운전자 요인 여부와 IIHS 오류 유형(인지 / 운전불능 / 판단·조작)을 붙였다.")]),
  bullet([t("ADAS 매칭: ", { bold: true }), t("원인 코드가 가리키는 사고 유형에 맞는 기능과 IIHS·HLDI(2023) 실도로 효과를 연결했다. 예) 안전거리 미확보 → 자동긴급제동(사고 -50%, 부상 사고 -56%).")]),
  bullet([t("차종 그룹: ", { bold: true }), t("자유 입력이라 표기가 제각각인 차종을 승용·SUV·택시·버스·트럭·이륜차·자전거·PM 등 12개로 정리했다.")]),
  bullet([t("목표값: ", { bold: true }), t("부상자 또는 사망자가 1명 이상인 사고 = 1. 보행자·자전거 사상자 수는 결과 자체라 입력에서 제외했다.")]),
  bullet([t("MySQL: ", { bold: true }), t("dim_factor(원인 사전)와 월별·원인별·시간대별 사실 테이블, 사고 표본 테이블로 nyc_crash DB를 만들고 같은 결과를 SQL로도 검증했다(윈도 함수로 전년 대비 증감, 연도별 원인 순위 등).")]),
];

// ── 3. 탐색
const s3 = [
  H1("3. 탐색적 데이터 분석", true),
  H2("3.1 사고는 줄었지만 다치는 비율은 올랐다"),
  ...img("fig01_yearly_trend.png", 560, "그림 1. 연도별 사고 건수, 부상자, 부상 사고 비율 (2013 ~ 2025)"),
  P("2020년 코로나 이후 사고 건수는 절반 아래로 떨어졌지만 부상자는 크게 줄지 않았다. 이동량 감소와 함께 가벼운 물피 사고가 덜 신고되는 변화가 섞여 있을 수 있어서, 이후 분석은 건수보다 부상·사망에 무게를 두었다."),
  H2("3.2 사고 원인: 사람 실수, 그중에서도 판단 실수"),
  ...img("fig02_factor_group_2025.png", 600, "그림 2. 2025년 원인 그룹별 사고 건수와 부상 사고 비율 (원인 미상 30.2% 제외)"),
  P("2025년 사고의 30.2%는 원인이 '미상'이다. 원인이 적힌 사고만 보면 94.4%가 운전자 요인으로, NHTSA의 94%와 거의 같았다. 가장 많은 원인은 운전 부주의·주의 분산(26.2%)이었고, 부상 사고 비율은 보행자·자전거 측 요인(82.6%)과 양보 위반·신호 무시 같은 판단·조작 실수(60.6%)가 가장 높았다."),
  P("IIHS 분류로 다시 나누면 원인 기록 사고 중 인지 오류가 37.5%, 운전불능(음주·졸음·건강)이 4.2%, 판단·조작이 52.7%였다. 이 비율은 2016년 이후 10년 동안 거의 변하지 않았다."),
  ...img("fig03_cause_share_trend.png", 480, "그림 3. 원인 구성 추이 (전체 사고 대비)"),
  H2("3.3 언제 위험한가"),
  ...img("fig04_hour_weekday.png", 580, "그림 4. 요일 × 시간대 사고 건수와 부상 사고 비율 (2022 ~ 2025)"),
  P("사고는 평일 15 ~ 17시에 가장 많고, 부상 사고 비율은 저녁 18 ~ 21시가 47% 안팎으로 가장 높았다. 심야·주말이 더 위험할 거라는 예상과 달리, 새벽 2 ~ 5시는 34% 수준으로 가장 낮았다. 자치구별로는 브루클린이 사고·부상 모두 가장 많았고 스태튼아일랜드가 가장 적었다."),
];

// ── 4. 모델
const mrow = metrics.map((r) => [r["모델"], (+r["ROC-AUC"]).toFixed(3), (+r["PR-AUC"]).toFixed(3), (+r["정확도"]).toFixed(3), (+r["F1"]).toFixed(3), (+r["Brier"]).toFixed(3)]);
const s4 = [
  H1("4. 부상 위험 예측 모델", true),
  P("2022 ~ 2024년 사고로 학습하고 2025년 사고로 평가했다(시간 순서 분리). 입력 변수는 시간(시·요일·월), 자치구, 위경도, 원인 그룹, 1·2번 차종, 차량 수, 이륜차·PM 포함 여부 등 원-핫 인코딩 후 53개다. XGBoost는 2024년을 검증 구간으로 조기 종료해 트리 수(312개)를 정한 뒤 2022 ~ 2024년 전체로 다시 학습했다."),
  table(["모델", "ROC-AUC", "PR-AUC", "정확도", "F1", "Brier"], mrow, [2560, 1360, 1360, 1360, 1360, 1360]),
  caption("표 1. 2025년 평가 데이터 성능"),
  P("XGBoost가 로지스틱 회귀보다 모든 지표에서 조금씩 나았다. 예측 확률 상위 10% 구간의 실제 부상 비율은 88.9%, 하위 10%는 17.4%로, 위험이 높은 사고와 낮은 사고는 분명히 구분했다. 다만 신고 데이터에는 속도·충돌 방향·안전벨트 같은 결정적인 정보가 없어서 ROC-AUC가 0.7 수준에 머문다. 이 모델은 개별 사고를 맞히기보다 어떤 조건이 위험을 올리는지 비교하는 데 썼다."),
  ...img("fig07_shap_importance.png", 360, "그림 5. 변수 중요도 (평균 |SHAP| 비중, 원-핫 변수는 원래 변수로 합산)"),
  ...img("fig08_shap_category.png", 540, "그림 6. 원인 그룹·1번 차종별 평균 SHAP (+이면 부상 위험 증가)"),
  bullet([t("이륜차·자전거·PM 포함 여부", { bold: true }), t("가 중요도 27.5%로 가장 컸다. 이런 사고는 실제로도 80% 넘게 사람이 다친다.")]),
  bullet([t("사고 원인", { bold: true }), t("(17.4%)에서는 보행자·자전거 측 요인과 판단·조작 실수가 위험을 올리고, 후진·차로 변경 사고는 대부분 접촉 수준이라 위험을 낮췄다.")]),
  bullet([t("시간대", { bold: true }), t("는 저녁 18 ~ 21시에 위험을 올리고 새벽 2 ~ 5시에 낮췄다. 탐색 단계의 결과가 다른 조건을 함께 넣어도 유지됐다.")]),
];

// ── 5. 예측
const btRow = bt.map((r) => [r["대상"] === "crashes" ? "사고 건수" : "부상자 수", r["모델"], (+r["MAE"]).toFixed(1), (+r["MAPE(%)"]).toFixed(2) + "%", r["기준선 대비 MAE 감소(%)"] + "%"]);
const s5 = [
  H1("5. 월별 사고·부상자 예측", true),
  P("코로나 이후 흐름이 달라져 2021년 1월 이후 월별 데이터로 학습했다. 2025년 5월까지로 학습해 이후 12개월을 맞혀 보는 백테스트로 세 모델을 비교하고, 대상별로 오차가 가장 작은 모델을 골랐다."),
  table(["대상", "모델", "MAE", "MAPE", "기준선 대비 MAE 감소"], btRow, [1500, 2400, 1500, 1500, 2460]),
  caption("표 2. 백테스트 결과 (2025.06 ~ 2026.05, 기준선 = 작년 같은 달 값)"),
  P("사고 건수는 꾸준히 줄어드는 추세가 뚜렷해서 로그 추세·계절 회귀가 기준선보다 오차를 19.3% 줄였고, 부상자는 추세보다 계절 변동이 커서 지수평활(ETS)이 40.9% 줄였다. 같은 데이터라도 대상에 따라 맞는 모델이 달랐다."),
  ...img("fig11_forecast.png", 600, "그림 7. 2026.06 ~ 2027.05 예측 (음영: 백테스트 오차율 기준 95% 범위)"),
  P("앞으로 12개월 사고는 약 79,851건(범위 73,846 ~ 85,852건)으로 직전 12개월보다 6.7% 줄고, 부상자는 약 50,058명(범위 47,051 ~ 53,068명)으로 0.6% 늘 것으로 예측됐다. 사고가 줄어도 부상자는 줄지 않는 흐름이 계속된다는 뜻이다."),
];

// ── 6. 시나리오
const scRow = sc.map((r) => [r["시나리오"], n(r["감소 사고"]), r["감소율(%) 사고"] + "%", n(r["감소 부상자"]), r["감소율(%) 부상자"] + "%", n(r["감소 사망자"])]);
const techRow = tech.map((r) => [r["adas_tech"], n(r["대상 사고"]), n(r["감소 사고"]), n(r["감소 부상자"])]);
const s6 = [
  H1("6. 자율주행·ADAS 시나리오", true),
  P("2025년 실제 사고(85,546건, 부상자 49,634명, 사망자 229명)를 기준으로 네 가지 시나리오를 계산했다."),
  bullet([t("A. ADAS 50% 보급: ", { bold: true }), t("B의 효과가 차량 절반에만 적용")]),
  bullet([t("B. ADAS 전면 보급: ", { bold: true }), t("원인 코드에 맞는 기능 1개씩 적용. 자동긴급제동(안전거리 미확보), 후측방 경고(무리한 차로 변경), 차로 이탈 경고(부적절한 차로 이용), 후방 자동제동(후진), 보행자 감지 AEB(보행자 사상 사고)")]),
  bullet([t("C. 자율주행(IIHS 기준): ", { bold: true }), t("인지 오류·운전불능 원인 사고를 모두 방지. 판단은 사람처럼 한다고 보는 보수적 가정")]),
  bullet([t("D. 운전자 요인 전부 제거: ", { bold: true }), t("사람 실수가 원인인 사고를 모두 막는 이론상 최대치")]),
  table(["시나리오", "감소 사고", "사고 %", "감소 부상자", "부상자 %", "감소 사망자"], scRow, [2760, 1300, 1100, 1400, 1300, 1500]),
  caption("표 3. 시나리오별 감소 효과 (2025년 기준, 사망자는 부상 사고 감소율 적용 가정)"),
  ...img("fig12_scenario.png", 540, "그림 8. 시나리오별 사고·부상자 감소율"),
  table(["ADAS 기능", "대상 사고", "감소 사고", "감소 부상자"], techRow, [3360, 2000, 2000, 2000]),
  caption("표 4. 시나리오 B의 기능별 효과"),
  P("현재 ADAS는 모든 차에 달아도 사고를 8.8% 줄이는 데 그쳤다. 효과가 큰 자동긴급제동과 후방 자동제동은 대상 사고 유형이 좁고, 가장 흔한 원인인 '부주의'와 '양보 위반'에 직접 대응하는 기능이 없기 때문이다. 자율주행 가정(C)은 사고 29.1%, 부상자 30.1%를 줄여 IIHS 연구의 '약 3분의 1'과 거의 같은 결과가 나왔다. 반면 '사람 실수를 모두 없앤다'는 D는 66 ~ 70%로, 업계가 말하는 큰 감소 효과를 내려면 자율주행차가 판단·조작에서도 사람보다 훨씬 나아야 한다."),
  P("예측값에 적용하면 앞으로 12개월 부상자는 현재 추세 50,058명에서 B 시나리오 44,452명, C 시나리오 34,991명이 된다."),
];

// ── 7. 대시보드, 8. 결론
const s7 = [
  H1("7. 대시보드", true),
  P("결과는 Power BI용 테이블(별 모양 구조, CSV·엑셀)과 DAX 측정값으로 정리했고, 같은 구성을 브라우저에서 바로 볼 수 있게 HTML 대시보드(뉴욕교통사고_자율주행_대시보드.html)로 만들었다. 현황 / 사고 원인 / 언제·어디서 / 부상 위험 모델 / 예측·시나리오 5개 탭으로 구성했다."),
  H1("8. 결론과 한계"),
  H2("결론"),
  bullet("사고의 대부분이 사람 실수라는 말은 데이터로도 맞았다(원인 기록 사고의 94%). 하지만 그중 '보는 능력'의 문제는 절반이 안 되고, 더 많은 것은 판단 실수였다."),
  bullet("그래서 지금 수준의 ADAS로 줄일 수 있는 사고는 10% 안팎, 판단은 사람 수준인 자율주행으로도 30% 정도다. 자율주행의 안전 효과는 '얼마나 잘 보는가'보다 '얼마나 보수적으로 판단하는가'에 달려 있다."),
  bullet("뉴욕시는 사고 건수보다 사고의 심각도가 문제다. 이륜차·자전거·PM 사고와 저녁 시간대 사고가 부상 위험을 크게 올리므로, 이 부분을 겨냥한 기술(보행자·자전거 감지 AEB)과 정책의 효과가 클 것으로 보인다."),
  H2("한계"),
  bullet("원인 코드는 출동 경찰관이 1번 차량에 대해 적은 것이라 실제 원인과 다를 수 있고, 30%는 '미상'이라 시나리오에서 빠진다. B ~ D는 실제보다 작게 나왔을 가능성이 있다."),
  bullet("ADAS 효과는 미국 전체 신고 사고로 잰 값이라 뉴욕처럼 저속·밀집 도로에서는 다를 수 있고, 기능 간 중복 효과는 고려하지 않았다."),
  bullet("모델은 표본(1/16)으로 학습했고, 신고 데이터에 속도·충돌 방향 정보가 없어 성능에 한계가 있다."),
  bullet("예측은 최근 추세가 이어진다는 가정이라 신고 기준이나 교통 정책이 바뀌면 크게 달라질 수 있다."),
  H1("참고 자료"),
  P("NYC Open Data / BigQuery 공개 데이터셋 bigquery-public-data.new_york_mv_collisions.nypd_mv_collisions"),
  P("NHTSA (2015). Critical Reasons for Crashes Investigated in the National Motor Vehicle Crash Causation Survey. DOT HS 812 115."),
  P("IIHS·HLDI (2023.7). Real-world benefits of crash avoidance technologies."),
  P("Mueller, A. S., Cicchino, J. B., & Zuby, D. S. (2020). What humanlike errors do autonomous vehicles need to avoid to maximize safety? Journal of Safety Research. (IIHS, 2020.6.4 발표)"),
  P("Cicchino, J. B. (2017). Effectiveness of forward collision warning and autonomous emergency braking systems in reducing front-to-rear crash rates. Accident Analysis & Prevention."),
];

const doc = new Document({
  creator: "방주성",
  title: "뉴욕시 교통사고 데이터로 본 자율주행·ADAS의 사고 감소 잠재력",
  styles: {
    default: { document: { run: { font: FONT, size: 20 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 30, bold: true, font: FONT, color: "16233A" }, paragraph: { spacing: { before: 240, after: 180 }, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 24, bold: true, font: FONT, color: "2F6FB3" }, paragraph: { spacing: { before: 200, after: 120 }, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [{ reference: "dot", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 500, hanging: 260 } } } }] }] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1300, right: 1273, bottom: 1300, left: 1273 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
      children: [t("뉴욕시 교통사고 × 자율주행 분석 · ", { size: 16, color: "8A93A3" }), new TextRun({ children: [PageNumber.CURRENT], size: 16, color: "8A93A3", font: FONT })] })] }) },
    children: [...cover, ...summary, ...s1, ...s2, ...s3, ...s4, ...s5, ...s6, ...s7],
  }],
});

Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(OUT, buf); console.log("저장:", OUT); });
