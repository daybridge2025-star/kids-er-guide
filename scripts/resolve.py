"""시설별 국립중앙의료원 hpid 후보 조회 (1회성). 인증키는 출력하지 않음."""
import os, sys, json, urllib.parse, urllib.request, xml.etree.ElementTree as ET
KEY = urllib.parse.unquote(os.environ["DATA_GO_KR_KEY"].strip())
URL = "https://apis.data.go.kr/B552657/HsptlAsembySearchService/getHsptlMdcncListInfoInqire"
# (페이지 id, 검색어, 주소 포함어)
Q = [("sejong-cnuh","세종충남대학교병원","세종"),("soonchunhyang-cheonan","순천향대학교","천안"),
 ("cnuh-daejeon","충남대학교병원","대전"),("dankook","단국대학교","천안"),("cbnu","충북대학교병원","청주"),
 ("eulji","을지대학교","대전"),("cj-hankook","한국병원","청주"),("cj-sungmo","청주성모병원","청주"),
 ("cj-hyosung","효성병원","청주"),("snubh","분당서울대학교병원","성남"),("bundang-cha","분당차병원","성남"),
 ("ajou","아주대학교병원","수원"),("samsung-seoul","삼성서울병원","강남"),("snuh-child","서울대학교병원","종로"),
 ("asan-child","서울아산병원","송파"),("severance-child","세브란스병원","서대문"),
 ("n-iwell","아이웰","청주"),("n-wellness","웰니스","청주"),("n-seoulkids","서울아동병원","청주"),
 ("n-joel","조엘","청주"),("n-bestian","베스티안","청주"),("n-choids","최동석소아","청주"),
 ("n-dtsungmo","동탄성모","화성"),("n-bestkids","베스트아이들","화성")]
out = ["# hpid 후보", ""]
for fid, qn, area in Q:
    u = URL + "?" + urllib.parse.urlencode({"serviceKey": KEY, "QN": qn, "pageNo": 1, "numOfRows": 50})
    try:
        root = ET.fromstring(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "kids-er-guide"}), timeout=30).read())
        items = [i for i in root.findall(".//item") if area in (i.findtext("dutyAddr") or "")]
        out.append(f"## {fid} ({qn}/{area}) → {len(items)}건 (code {root.findtext('.//resultCode')})")
        for i in items[:6]:
            g = lambda t: i.findtext(t) or ""
            out.append(f"- {g('hpid')} | {g('dutyName')} | {g('dutyAddr')} | {g('dutyTel1')} | ER={g('dutyEryn')} | {g('wgs84Lat')},{g('wgs84Lon')}")
    except Exception as e:
        out.append(f"## {fid} ERROR {type(e).__name__}: {str(e)[:200]}")
r = "\n".join(out).replace(KEY, "***"); print(r)
open(os.environ.get("GITHUB_STEP_SUMMARY", "/dev/null"), "a", encoding="utf-8").write(r)
