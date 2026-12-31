# 1231A 售詳情補齊：sale.591 詳情頁 via egressd b591
# 鐵律示範(12-31)：雙存 = raw HTML gz 落 /mnt/d/h-data/raw + 全欄位抽取直通
# 用法: python3 fetch_sale_details_1231a.py [--limit N]
import gzip, hashlib, json, random, re, sys, time
from pathlib import Path
from datetime import datetime, timezone
sys.path.insert(0, str(Path.home() / "Rebuild202612/hermes-egressd"))
from egressd_client import EgressClient

TASK = Path.home() / "Task1231A"
RAW = Path("/mnt/d/h-data/raw/591detail/20261231")
RAW.mkdir(parents=True, exist_ok=True)
OUT = TASK / "details_sale.jsonl"
IDX = RAW / "index_sale.jsonl"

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

raw = json.load(open(TASK / "1231A_raw.json", encoding="utf-8"))
todo = [x for x in raw["sale_591"] if x["pk"] not in done]
if LIMIT:
    todo = todo[:LIMIT]
print(f"sale 待抓 {len(todo)}（已完成 {len(done)}）")

c = EgressClient("/run/user/1000/hermes-egressd/egressd.sock", default_trace_id="1231a-saledetail")

LABEL_PAIRS = re.compile(
    r'attribute-title[^>]*>([^<]{1,20})</[^>]+>\s*(?:<[^>]+>)*\s*<[^>]*attribute-(?:text|more)[^>]*>([^<]{1,60})<')

def extract_all(html):
    """全欄直通：ld+json 整節＋n-decorate-works 屬性＋所有 detail-house-key 標籤對。"""
    out = {}
    # 1) ld+json Apartment 節點整包（含 geo/floorSize/numberOfRooms/address...）
    for blk in re.findall(r'<script[^>]*ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            d = json.loads(blk)
        except Exception:
            continue
        for g in d.get("@graph", []):
            t = g.get("@type")
            types = t if isinstance(t, list) else [t]
            if any(x in ("Residence", "ResidentialBuilding", "Apartment", "Product") for x in types):
                out["ld_apartment"] = g
                break
    # 2) 格局：n-decorate-works room/hall/bath/size
    m = re.search(r"<n-decorate-works([^>]{1,400})>", html)
    if m:
        at = dict(re.findall(r'([a-z-]+)="([^"]{1,40})"', m.group(1)))
        if at.get("room") and at.get("hall"):
            out["廳房數量"] = f'{at["room"]}房{at["hall"]}廳'
        if at.get("bath"):
            out["衛浴數量"] = f'{at["bath"]}衛'
        if at.get("size"):
            out["decorate_size"] = at["size"]
        if at.get("region-id"):
            out["region_id"] = at["region-id"]
    # 3) detail-house-key 標籤→值（值有隔字空格，去空格）
    for mm in re.finditer(r'detail-house-key"[^>]*>([^<$]{2,12})</', html):
        label = re.sub(r"\s+", "", mm.group(1)).replace("：", "")
        if not label or label.startswith("$"):
            continue
        seg = "<" + html[mm.end():mm.end() + 500]  # 標籤正規表達式的 </ 吃掉了 <
        txt = re.sub(r"<[^>]+>", "|", seg)
        if "：" not in txt and ":" not in txt:
            continue
        after = re.split(r"[：:]", txt, 1)[1]
        # 值＝「：」後第一個有意義片段（隔字渲染：每個字可能各佔一行，單字片段需併字）
        chunks = [re.sub(r"\s+", "", c) for c in re.split(r"\|{1,}|(?:\s{2,})", after)]
        val = ""
        started = False
        for c in chunks:
            if not c:
                continue
            if not started:
                if not re.search(r"[\u4e00-\u9fff0-9]", c):
                    continue
                val, started = c[:40], True
                if len(c) > 1:
                    break
                continue
            # val 開頭為單字：併後續單字片段直到多字片段
            if len(c) == 1 and re.match(r"[\u4e00-\u9fff0-9]", c) and len(val) < 4:
                val += c
                continue
            break
        if val and label not in out:
            out[label] = val
    # 4) 兜底文字格局 + keyNo + title
    t = re.sub(r"<[^>]+>", " ", html)
    if "廳房數量" not in out:
        m = re.search(r"(\d+)\s*房\s*(\d+)\s*廳", t) or re.search(r"(\d+)室(\d+)廳", t)
        if m:
            out["廳房數量"] = f"{m.group(1)}房{m.group(2)}廳"
    m = re.search(r'"keyNo"\s*:\s*"?(\d{6,10})', html)
    if m:
        out["keyNo"] = m.group(1)
    m = re.search(r"<title>([^<]{1,80})", html)
    if m:
        out["title_tag"] = m.group(1).strip()
    return out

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
