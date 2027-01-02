# 1231A 售詳情補齊：sale.591 詳情頁 via egressd b591
# 鐵律示範(12-31)：雙存 = raw HTML gz 落 /mnt/d/h-data/raw + 全欄位抽取直通
# 用法: python3 fetch_sale_details_1231a.py [--limit N]
import gzip, hashlib, json, random, re, sys, time
from pathlib import Path
from datetime import datetime, timezone
sys.path.insert(0, str(Path.home() / "Rebuild202612/hermes-egressd"))
from egressd_client import EgressClient

TASK = Path.home() / "Task0101A"
RAW = Path("/mnt/d/h-data/raw/591detail/20270101")
RAW.mkdir(parents=True, exist_ok=True)
OUT = TASK / "details.jsonl"
IDX = RAW / "index.jsonl"

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
HDRS = {
    "User-Agent": UA,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "zh-TW,zh;q=0.9,en-US;q=0.8,en;q=0.7",
    "Sec-Ch-Ua": '"Chromium";v="131", "Google Chrome";v="131", "Not_A Brand";v="24"',
    "Sec-Ch-Ua-Mobile": "?0",
    "Sec-Ch-Ua-Platform": '"Windows"',
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "same-origin",
    "Sec-Fetch-User": "?1",
    "Upgrade-Insecure-Requests": "1",
    "Referer": "https://sale.591.com.tw/home/list?keyword=&region=15",
}

LIMIT = None
if "--limit" in sys.argv:
    LIMIT = int(sys.argv[sys.argv.index("--limit") + 1])

done = set()
if OUT.exists():
    for ln in OUT.read_text(encoding="utf-8").splitlines():
        try:
            done.add(json.loads(ln)["pk"])
        except Exception:
            pass

import csv
todo = []
with open(TASK / "fetch_urls.csv", encoding="utf-8") as fh:
    for r in csv.DictReader(fh):
        todo.append({"pk": r["pk"], "url": r["url"]})
todo = [x for x in todo if x["pk"] not in done]
if LIMIT:
    todo = todo[:LIMIT]
print(f"sale 待抓 {len(todo)}（已完成 {len(done)}）")

def _egress_ip():
    # dynamic 桶（12-30 IP 輪替制）必宣告實際 IP：未宣告落 @local 舊帳，
    # 重撥換 IP 後會被舊帳 daily_budget 誤拒（01-01 實測踩到）。
    import urllib.request
    for svc in ("https://api.ipify.org?format=json", "https://ifconfig.me/ip"):
        try:
            t = urllib.request.urlopen(svc, timeout=10).read().decode().strip()
            if t.startswith("{"):
                t = json.loads(t)["ip"]
            if re.match(r"^\d+\.\d+\.\d+\.\d+$", t):
                return t
        except Exception:
            pass
    return "local"


_eg = _egress_ip()
print(f"宣告出口 IP = {_eg}")
c = EgressClient("/run/user/1000/hermes-egressd/egressd.sock",
                 default_trace_id="0101a-detail", egress=_eg)

from detail_parse import LABEL_PAIRS, extract_all  # 解析正典在 detail_parse.py

consec_fail = 0
n_ok = 0
for i, x in enumerate(todo):
    pk = x["pk"]
    url = f"https://sale.591.com.tw/home/house/detail/2/{pk}.html"
    try:
        r = c.get(url, headers=HDRS, timeout_s=45.0)
        ok = r.status_code == 200 and len(r.text) > 20000
        if not ok:
            if r.status_code == 404:
                # 下架/無此詳情頁：記 not_found，下次續抓不重試
                rec = {"pk": pk, "url": url, "ts": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
                       "http": 404, "fields": {}, "not_found": True}
                with open(OUT, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                print(f"[{i}] {pk} 404 下架記檔", flush=True)
                continue
            consec_fail += 1
            print(f"[{i}] {pk} HTTP {r.status_code} len {len(r.text)}", flush=True)
            if consec_fail >= 3:
                print("ABORT: 3 consecutive failures", flush=True)
                sys.exit(3)
            continue
        html = r.text
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        body = gzip.compress(html.encode("utf-8"), 6)
        sha = hashlib.sha256(html.encode("utf-8")).hexdigest()
        (RAW / f"{pk}.html.gz").write_bytes(body)
        fields = extract_all(html)
        rec = {"pk": pk, "url": url, "ts": ts, "sha256": sha,
               "raw_gz": f"{RAW}/{pk}.html.gz", "raw_bytes": len(body),
               "http": r.status_code, "fields": fields,
               "has_layout": ("廳房數量" in fields or "室" in json.dumps(fields, ensure_ascii=False))}
        with open(OUT, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        with open(IDX, "a", encoding="utf-8") as f:
            f.write(json.dumps({"pk": pk, "url": url, "ts": ts, "sha256": sha,
                                "gz_bytes": len(body)}, ensure_ascii=False) + "\n")
        consec_fail = 0
        n_ok += 1
        if LIMIT or i < 3 or i % 20 == 0:
            print(f"[{i}] {pk} ok fields={len(fields)} 格局={fields.get('廳房數量')} "
                  f"衛浴={fields.get('衛浴數量')} keyNo={fields.get('keyNo')}", flush=True)
    except Exception as e:
        msg = str(e)[:120]
        if "rate_exhausted" in msg or "RetryAfter" in type(e).__name__ or "no_slot" in msg:
            wait = getattr(e, "retry_after_s", None) or 60
            wait = min(float(wait) + random.uniform(2, 8), 900)
            print(f"[{i}] {pk} 額度等待 {wait:.0f}s", flush=True)
            time.sleep(wait)
            continue
        consec_fail += 1
        print(f"[{i}] {pk} ERR {type(e).__name__} {msg}", flush=True)
        if consec_fail >= 3:
            print("ABORT: 3 consecutive exceptions", flush=True)
            sys.exit(3)
print(f"DONE ok={n_ok}/{len(todo)}")
