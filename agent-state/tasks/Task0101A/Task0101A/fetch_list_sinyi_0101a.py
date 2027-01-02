# 0101A 信義台南列表腿：curl_cffi/chrome131 via egressd bsinyi（繞 sidecar 瀏覽器攔除）
# 鐵律雙存(12-31)：raw 原文 gz ＋ 全欄位 payload 直通（__NEXT_DATA__ buyReducer.list 每筆）
# 用法: python3 fetch_list_sinyi_0101a.py [--max-pages N]
import gzip, json, random, re, sys, time
from pathlib import Path
from datetime import datetime, timezone

sys.path.insert(0, str(Path.home() / "Rebuild202612/hermes-egressd"))
from egressd_client import EgressClient
from curl_cffi import requests as cr

TASK = Path.home() / "Task0101A"
RAW = Path("/mnt/d/h-data/raw/sinyilist/20270101")
RAW.mkdir(parents=True, exist_ok=True)
OUT = TASK / "sinyi_list.jsonl"
MAXP = 200
if "--max-pages" in sys.argv:
    MAXP = int(sys.argv[sys.argv.index("--max-pages") + 1])

done_pages = set()
done_pks = set()
if OUT.exists():
    for ln in OUT.read_text(encoding="utf-8").splitlines():
        try:
            d = json.loads(ln)
            done_pages.add(d.get("_page"))
            done_pks.add(d.get("houseNo"))
        except Exception:
            pass
print(f"已收頁 {sorted(x for x in done_pages if x)[:5]}… 共{len(done_pages)}頁 pk {len(done_pks)}", flush=True)


def _egress_ip():
    # dynamic 桶必宣告實際 IP（12-30 IP 輪替制；未宣告落 @local 混帳）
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
    "Referer": "https://www.sinyi.com.tw/",
}

eg = _egress_ip()
print(f"宣告出口 IP = {eg}", flush=True)
c = EgressClient("/run/user/1000/hermes-egressd/egressd.sock",
                 default_trace_id="0101a-sinyi-list", egress=eg)

consec = 0
n_new = 0
with open(OUT, "a", encoding="utf-8") as fh:
    for pg in range(1, MAXP + 1):
        if pg in done_pages:
            continue
        url = f"https://www.sinyi.com.tw/buy/list/Tainan-city/{pg}"
        try:
            r = c.get(url, headers=HDRS, timeout_s=45.0)
            ok = r.status_code == 200 and "__NEXT_DATA__" in r.text
            if not ok:
                raise RuntimeError(f"status={r.status_code} len={len(r.text)}")
            m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',
                          r.text, re.S)
            data = json.loads(m.group(1))
            lst = (data.get("props", {}).get("initialReduxState", {})
                   .get("buyReducer", {}).get("list") or [])
            ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            (RAW / f"p{pg}.html.gz").write_bytes(gzip.compress(r.text.encode("utf-8")))
            added = 0
            for it in lst:
                if it.get("houseNo") in done_pks:
                    continue
                rec = dict(it)
                rec["_page"] = pg
                rec["_url"] = url
                rec["_ts"] = ts
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                done_pks.add(it.get("houseNo"))
                added += 1
            fh.flush()
            n_new += added
            consec = 0
            print(f"[{pg}] ok items={len(lst)} 新增={added} 累計pk={len(done_pks)}", flush=True)
            if not lst:
                print(f"page {pg} 空清單 → 列表收工", flush=True)
                break
        except Exception as e:
            consec += 1
            print(f"[{pg}] ERR {type(e).__name__} {str(e)[:90]} (連續{consec})", flush=True)
            if consec >= 3:
                print("ABORT: 3 consecutive", flush=True)
                sys.exit(3)
        time.sleep(random.uniform(1.0, 3.0))  # 01-01 Ed令加速：節拍交給桶（7/min+gap6~10）
print(f"列表腿結束：本輪新增 {n_new}，累計 {len(done_pks)} 掛牌、{len(done_pages)} 頁")
