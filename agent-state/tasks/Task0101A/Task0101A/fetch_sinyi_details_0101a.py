# 0101A 信義詳情腿（Ed 01-02 今令：信義全部抓完）
# curl_cffi/chrome131 三同指紋 via egressd bsinyi（與列表腿同骨架）；雙存＝payload 全欄＋raw html 落盤
import json, sys, time, gzip, os
from pathlib import Path
from datetime import datetime
sys.path.insert(0, str(Path.home() / "Rebuild202612/hermes-egressd"))
from egressd_client import EgressClient

TASK = Path.home() / "Task0101A"
RAW = TASK / "raw_sinyi"
RAW.mkdir(exist_ok=True)
# 01-02 加速分片：SHARD=k/N（預設 0/1 單腳手）；w>0 寫檔寫分身檔，避免交錯寫
WK = int(os.environ.get("SHARD", "0").split("/")[0]) if "SHARD" in os.environ else 0
WN = int(os.environ.get("SHARD", "0").split("/")[1]) if "SHARD" in os.environ else 1
OUT = (TASK / "sinyi_details.jsonl") if WK == 0 else (TASK / f"sinyi_details.w{WK}.jsonl")
LOG = TASK / "fetch_sinyi_detail.log"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "zh-TW,zh;q=0.9,en-US;q=0.8",
    "Sec-Ch-Ua": '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
    "Sec-Ch-Ua-Mobile": "?0",
    "Sec-Ch-Ua-Platform": '"Windows"',
    "Sec-Fetch-Dest": "document", "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "same-origin", "Sec-Fetch-User": "?1",
    "Upgrade-Insecure-Requests": "1",
    "Referer": "https://www.sinyi.com.tw/",
}
def _egress_ip():
    import urllib.request
    for svc in ("https://api.ipify.org?format=json", "https://ifconfig.me/ip"):
        try:
            t = urllib.request.urlopen(svc, timeout=10).read().decode().strip()
            if t.startswith("{"):
                t = json.loads(t)["ip"]
            if t.count(".") == 3:
                return t
        except Exception:
            continue
    raise RuntimeError("egress ip probe failed")

eg = _egress_ip()

def log(s):
    line = f"[{datetime.now():%m-%d %H:%M}] {s}"
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")

log(f"宣告出口 IP = {eg}")
c = EgressClient("/run/user/1000/hermes-egressd/egressd.sock",
                 default_trace_id="0101a-sinyi-detail", egress=eg)

done = set()
for _f in sorted(TASK.glob("sinyi_details*.jsonl")):
    for l in open(_f, encoding="utf-8"):
        try:
            done.add(str(json.loads(l)["pk"]))
        except Exception:
            pass

CLAT, CLON = 22.998963, 120.217171
def hav(a, b, x, y):
    from math import pi, sin, cos, asin, sqrt
    p = pi / 180
    return 2 * 6371000 * asin(sqrt(sin((x-a)*p/2)**2 + cos(a*p)*cos(x*p)*sin((y-b)*p/2)**2))

def cand_score(r):
    # 口徑候選優先：在售＋低總價＋型態可能公寓/透天 → 分數小者先抓
    tp = float(r.get("totalPrice") or r.get("priceFirst") or 99999)
    kind_ok = 0 if str(r.get("kind", "售")) in ("售", "1", "") else 5
    cheap = 0 if tp <= 11000000 else (1 if tp <= 16000000 else 3)
    return (kind_ok + cheap, tp)

rows = []
for l in open(TASK / "sinyi_list.jsonl", encoding="utf-8"):
    r = json.loads(l)
    pk = str(r.get("houseNo") or "")
    if not pk or pk in done or not r.get("latitude"):
        continue
    if hav(CLAT, CLON, float(r["latitude"]), float(r["longitude"])) > 2000:
        continue
    rows.append((pk, r))
rows.sort(key=lambda t: (cand_score(t[1])[0], cand_score(t[1])[1], t[0]))  # pk 决胜＝分片確定性
if WN > 1:
    rows = [t for i, t in enumerate(rows) if i % WN == WK]
log(f"待抓 {len(rows)}（已抓 {len(done)}），口徑候選優先 [shard {WK}/{WN}]")

err = 0
for i, (pk, r) in enumerate(rows):
    url = f"https://www.sinyi.com.tw/buy/house/{pk}"
    try:
        resp = c.get(url, headers=HEADERS, timeout_s=30.0)
        code = resp.status_code
        if code == 404:
            with open(OUT, "a", encoding="utf-8") as f:
                f.write(json.dumps({"pk": pk, "not_found": True, "http": 404,
                                    "ts": datetime.now().isoformat()}, ensure_ascii=False) + "\n")
            log(f"[{i}] {pk} 404 下架記檔"); err = 0; continue
        if code != 200:
            log(f"[{i}] {pk} HTTP {code}"); err += 1
            if err >= 3: log("ABORT: 3 consecutive exceptions"); break
            time.sleep(20); continue
        err = 0
        rawp = RAW / f"{pk}.html.gz"
        with gzip.open(rawp, "wt", encoding="utf-8") as f:
            f.write(resp.text)
        rec = {"pk": pk, "url": url, "http": 200, "raw_gz": str(rawp),
               "lat": r.get("latitude"), "lon": r.get("longitude"),
               "list_fields": r, "ts": datetime.now().isoformat()}
        with open(OUT, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        if i % 25 == 0: log(f"[{i}] {pk} ok len={len(resp.text)}")
    except Exception as e:
        msg = str(e)[:120]
        log(f"[{i}] {pk} ERR {msg}")
        err += 1
        if "daily_budget" in msg: log("QUOTA_WAIT: 額度到線，等看門狗重撥"); break
        if err >= 3: log("ABORT: 3 consecutive exceptions"); break
        time.sleep(20)
log(f"本輪結束 剩={len(rows)-i-1 if rows else 0}")
