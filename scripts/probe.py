"""공공데이터 API 응답 시험 (인증키는 로그에 출력하지 않음)."""
import os, sys, urllib.parse, urllib.request, xml.etree.ElementTree as ET, json

KEY = os.environ.get("DATA_GO_KR_KEY", "").strip()
if not KEY:
    sys.exit("DATA_GO_KR_KEY secret is empty")
if "%" in KEY:  # Encoding 키가 들어온 경우 Decoding 형태로 통일
    KEY = urllib.parse.unquote(KEY)

NMC = "https://apis.data.go.kr/B552657"
HIRA = "https://apis.data.go.kr/B551182"
PROBES = [
    ("응급실 실시간 가용병상(세종)", f"{NMC}/ErmctInfoInqireService/getEmrrmRltmUsefulSckbdInfoInqire", {"STAGE1": "세종특별자치시"}),
    ("중증질환 수용가능(세종)", f"{NMC}/ErmctInfoInqireService/getSrsillDissAceptncPosblInfoInqire", {"STAGE1": "세종특별자치시"}),
    ("응급실·중증질환 메시지(세종)", f"{NMC}/ErmctInfoInqireService/getEmrrmSrsillDissMsgInqire", {"Q0": "세종특별자치시"}),
    ("응급의료기관 목록(세종)", f"{NMC}/ErmctInfoInqireService/getEgytListInfoInqire", {"Q0": "세종특별자치시"}),
    ("응급의료기관 목록(충북 청주)", f"{NMC}/ErmctInfoInqireService/getEgytListInfoInqire", {"Q0": "충청북도", "Q1": "청주시"}),
    ("달빛어린이병원 목록(세종)", f"{NMC}/HsptlAsembySearchService/getBabyListInfoInqire", {"Q0": "세종특별자치시"}),
    ("달빛어린이병원 목록(충북)", f"{NMC}/HsptlAsembySearchService/getBabyListInfoInqire", {"Q0": "충청북도"}),
    ("병·의원 이름검색(최동석)", f"{NMC}/HsptlAsembySearchService/getHsptlMdcncListInfoInqire", {"QN": "최동석"}),
    ("심평원 병원기본목록(청주효성병원)", f"{HIRA}/hospInfoServicev2/getHospBasisList", {"yadmNm": "효성병원"}),
    ("심평원 병원기본목록(세종 전체 건수)", f"{HIRA}/hospInfoServicev2/getHospBasisList", {"sidoCd": "410000"}),
]

def call(url, params):
    q = {"serviceKey": KEY, "pageNo": "1", "numOfRows": "100", **params}
    req = urllib.request.Request(url + "?" + urllib.parse.urlencode(q), headers={"User-Agent": "kids-er-guide"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.read().decode("utf-8", "replace")

out = ["# API probe report", ""]
for name, url, params in PROBES:
    shown = {k: v for k, v in params.items()}
    out.append(f"## {name}\n- endpoint: `{url.split('apis.data.go.kr')[1]}` params={json.dumps(shown, ensure_ascii=False)}")
    try:
        status, body = call(url, params)
        try:
            root = ET.fromstring(body)
            code = root.findtext(".//resultCode"); msg = root.findtext(".//resultMsg")
            total = root.findtext(".//totalCount")
            items = root.findall(".//item")
            out.append(f"- HTTP {status} resultCode={code} msg={msg} totalCount={total} items={len(items)}")
            if items:
                out.append(f"- fields: {', '.join(c.tag for c in items[0])}")
                for it in items[:30]:
                    nm = it.findtext("dutyName") or it.findtext("yadmNm") or ""
                    extra = {t: it.findtext(t) for t in ("hpid", "dutyAddr", "addr", "dutyTel1", "dutyTel3", "telno", "wgs84Lat", "wgs84Lon", "XPos", "YPos", "hvidate", "hvec", "symBlkMsg", "symTypCodMag", "symBlkSttDtm", "symBlkEndDtm", "MKioskTy25", "dutyEryn") if it.findtext(t) not in (None, "")}
                    out.append(f"  - {nm} {json.dumps(extra, ensure_ascii=False)}")
        except ET.ParseError:
            out.append(f"- HTTP {status} (non-XML) {body[:300]!r}")
    except Exception as e:
        out.append(f"- ERROR {type(e).__name__}: {str(e)[:300]}")
    out.append("")

report = "\n".join(out).replace(KEY, "***")
print(report)
with open("probe-report.md", "w", encoding="utf-8") as f:
    f.write(report)
if os.environ.get("GITHUB_STEP_SUMMARY"):
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
        f.write(report)
