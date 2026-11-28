"""규칙 기반 자동 갱신.
  realtime: 응급실 가용병상·응급실 메시지 → 페이지에 주입 (매시간)
  daily:    기관 기본정보(좌표·전화·진료시간) + 폐업 감지 → data/basic.json 갱신 (매일)
인증키는 출력하지 않는다. API 오류는 '미확인'으로 두고 폐업으로 세지 않는다."""
import json, os, sys, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = urllib.parse.unquote(os.environ.get("DATA_GO_KR_KEY", "").strip())
NMC = "https://apis.data.go.kr/B552657"
MISS_LIMIT = 2  # 연속 미조회 일수 → 숨김

def log(*a): print(*[str(x).replace(KEY, "***") if KEY else x for x in a], flush=True)

def call(path, params):
    """(items, ok). ok=False면 API 오류(폐업 판정에 쓰지 않음)."""
    q = {"serviceKey": KEY, "pageNo": "1", "numOfRows": "1000", **params}
    url = f"{NMC}/{path}?" + urllib.parse.urlencode(q)
    for attempt in range(2):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "kids-er-guide"}), timeout=40) as r:
                root = ET.fromstring(r.read())
            if root.findtext(".//resultCode") != "00":
                log("API code", path, root.findtext(".//resultCode"), root.findtext(".//resultMsg"))
                continue
            return [{c.tag: (c.text or "").strip() for c in it} for it in root.findall(".//item")], True
        except Exception as e:
            log("API error", path, type(e).__name__, str(e)[:200])
    return [], False

def load(p, default):
    try:
        with open(os.path.join(ROOT, p), encoding="utf-8") as f: return json.load(f)
    except FileNotFoundError: return default

def save(p, obj):
    with open(os.path.join(ROOT, p), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, sort_keys=True); f.write("\n")

FAC = load("data/facilities.json", {})["facilities"]

def daily():
    basic = load("data/basic.json", {"hpid": {}})
    gone_new = []
    for fid, m in FAC.items():
        h = m["hpid"]; prev = basic["hpid"].get(h, {"miss": 0})
        items, ok = call("HsptlAsembySearchService/getHsptlBassInfoInqire", {"HPID": h})
        it = next((i for i in items if i.get("hpid") == h), None)
        if not ok:
            log("skip (API 오류, 판정 보류)", fid); continue
        if it is None:
            prev["miss"] = prev.get("miss", 0) + 1
            if prev["miss"] == MISS_LIMIT: gone_new.append((fid, prev.get("name", fid)))
            log("미조회", fid, prev["miss"])
        else:
            times = {str(d): [it.get(f"dutyTime{d}s", ""), it.get(f"dutyTime{d}c", "")] for d in range(1, 9) if it.get(f"dutyTime{d}s")}
            prev = {"name": it.get("dutyName", ""), "addr": it.get("dutyAddr", ""), "tel1": it.get("dutyTel1", ""),
                    "tel3": it.get("dutyTel3", ""), "lat": float(it["wgs84Lat"]) if it.get("wgs84Lat") else None,
                    "lng": float(it["wgs84Lon"]) if it.get("wgs84Lon") else None, "eryn": it.get("dutyEryn", ""),
                    "times": times, "miss": 0}
        prev["gone"] = prev.get("miss", 0) >= MISS_LIMIT
        basic["hpid"][h] = prev
    basic["checked_at"] = datetime.now(KST).strftime("%Y-%m-%d")
    save("data/basic.json", basic)
    with open(os.path.join(ROOT, "gone_new.json"), "w", encoding="utf-8") as f: json.dump(gone_new, f, ensure_ascii=False)

def realtime():
    ers = {m["hpid"] for m in FAC.values() if m["er"]}
    sidos = sorted({m["sido"] for m in FAC.values() if m["er"]})
    beds, msgs, ok_all = {}, {}, True
    for s in sidos:
        items, ok = call("ErmctInfoInqireService/getEmrrmRltmUsefulSckbdInfoInqire", {"STAGE1": s}); ok_all &= ok
        for i in items:
            if i.get("hpid") in ers: beds[i["hpid"]] = {"hvec": i.get("hvec", ""), "at": i.get("hvidate", "")}
        items, ok = call("ErmctInfoInqireService/getEmrrmSrsillDissMsgInqire", {"Q0": s}); ok_all &= ok
        for i in items:
            if i.get("hpid") in ers and i.get("symBlkMsg"):
                msgs.setdefault(i["hpid"], []).append({"msg": i["symBlkMsg"], "kind": i.get("symTypCodMag", ""),
                                                       "from": i.get("symBlkSttDtm", ""), "to": i.get("symBlkEndDtm", "")})
    return {"beds": beds, "msgs": msgs, "complete": ok_all}

def build(rt):
    basic = load("data/basic.json", {"hpid": {}})
    live = {"generated": datetime.now(KST).strftime("%Y-%m-%dT%H:%M:%S+09:00"), "checked": basic.get("checked_at"),
            "complete": rt["complete"], "fac": {}}
    for fid, m in FAC.items():
        h = m["hpid"]; b = basic["hpid"].get(h, {})
        live["fac"][fid] = {"hpid": h, "lat": b.get("lat"), "lng": b.get("lng"), "times": b.get("times", {}), "tel1": b.get("tel1", ""),
                            "gone": b.get("gone", False), "beds": rt["beds"].get(h), "msgs": rt["msgs"].get(h, [])}
    with open(os.path.join(ROOT, "src/index.html"), encoding="utf-8") as f: html = f.read()
    marker = "/*LIVE_JSON*/null"
    assert html.count(marker) == 1, "LIVE marker missing"
    blob = json.dumps(live, ensure_ascii=False).replace("</", "<\\/")
    os.makedirs(os.path.join(ROOT, "site"), exist_ok=True)
    with open(os.path.join(ROOT, "site/index.html"), "w", encoding="utf-8") as f: f.write(html.replace(marker, blob))
    with open(os.path.join(ROOT, "site/live.json"), "w", encoding="utf-8") as f: json.dump(live, f, ensure_ascii=False)
    log("built", len(rt["beds"]), "beds,", sum(len(v) for v in rt["msgs"].values()), "msgs, complete=", rt["complete"])

if __name__ == "__main__":
    if not KEY: sys.exit("DATA_GO_KR_KEY missing")
    if "daily" in sys.argv: daily()
    rt = realtime()
    if not rt["beds"] and not rt["msgs"]:
        sys.exit("realtime fetch returned nothing — keep previous deployment")
    build(rt)
