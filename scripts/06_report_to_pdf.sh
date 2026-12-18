#!/bin/bash
# docx 보고서 → PDF (LibreOffice). 한글 자간이 벌어지지 않게 ODT 단계에서 autospace를 끈다.
set -e
cd "$(dirname "$0")/.."
NODE_PATH=$(npm root -g) REPORT_FONT="${REPORT_FONT:-Noto Sans CJK KR}" node scripts/06_build_report.js build/report.docx
cd build
soffice --headless --convert-to odt report.docx >/dev/null 2>&1
python3 - <<'PY'
import zipfile
zin = zipfile.ZipFile("report.odt"); zout = zipfile.ZipFile("report_na.odt", "w")
for name in ["mimetype"] + [n for n in zin.namelist() if n != "mimetype"]:
    data = zin.read(name)
    if name in ("styles.xml", "content.xml"):
        data = data.replace(b'style:text-autospace="ideograph-alpha"', b'style:text-autospace="none"')
    zout.writestr(zin.getinfo(name), data, compress_type=zipfile.ZIP_STORED if name == "mimetype" else zipfile.ZIP_DEFLATED)
zout.close()
PY
soffice --headless --convert-to pdf report_na.odt >/dev/null 2>&1
cp report_na.pdf "../뉴욕교통사고_자율주행_보고서.pdf"
echo "PDF 저장 완료"
