# 1231A 增補：透天候選詳情抓取（鐵律雙存：raw gz＋全欄直通）
# HDRS/extract_all＝自 fetch_sale_details_1231a.py 正典逐字複製（同源參數；改那邊必同步這裡）
import gzip, hashlib, importlib.util, json, random, re, sys, time
from pathlib import Path
from datetime import datetime, timezone
sys.path.insert(0, str(Path.home() / "Rebuild202612/hermes-egressd"))
from egressd_client import EgressClient
sys.path.insert(0, str(Path.home() / "Task1231A"))
import tngeo_1231 as G

TASK = Path.home() / "Task1231A"
RAW = Path("/mnt/d/h-data/raw/591detail/20261231_tt")
RAW.mkdir(parents=True, exist_ok=True)
OUT = TASK / "tt_details.jsonl"
IDX = RAW / "index_tt.jsonl"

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

LABEL_PAIRS = re.compile(
    r'attribute-title[^>]*>([^<]{1,20})</[^>]+>\s*(?:<[^>]+>)*\s*<[^>]*attribute-(?:text|more)[^>]*>([^<]{1,60})<')

def extract_all(html):
    """全欄直通（正典＝fetch_sale_details_1231a.py，逐字複製）。"""
    out = {}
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
    for mm in re.finditer(r'detail-house-key"[^>]*>([^<$]{2,12})</', html):
        label = re.sub(r"\s+", "", mm.group(1)).replace("：", "")
        if not label or label.startswith("$"):
            continue
        seg = "<" + html[mm.end():mm.end() + 500]
        txt = re.sub(r"<[^>]+>", "|", seg)
        if "：" not in txt and ":" not in txt:
            continue
        after = re.split(r"[：:]", txt, 1)[1]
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
            if len(c) == 1 and re.match(r"[\u4e00-\u9fff0-9]", c) and len(val) < 4:
                val += c
                continue
            break
        if val and label not in out:
            out[label] = val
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

done = set()
if OUT.exists():
    for ln in OUT.read_text(encoding="utf-8").splitlines():
        try:
            done.add(json.loads(ln)["pk"])
        except Exception:
            pass
rawtt = json.load(open(TASK / "1231A_tt_raw.json", encoding="utf-8"))
todo = rawtt["tt_candidates"] + rawtt["tt_pending_geo"]
todo = [x for x in todo if x["pk"] not in done]
print(f"tt 待抓 {len(todo)}（已完成 {len(done)}）")

c = EgressClient("/run/user/1000/hermes-egressd/egressd.sock", default_trace_id="1231a-ttdetail")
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
        # 詳情地址重定位（快照定位失敗者）
        ld = fields.get("ld_apartment") or {}
        a = ld.get("address")
        if isinstance(a, dict):
            addr = a.get("street") or a.get("addressLocality") or ""
        else:
            addr = str(a or "")
        dist = None
        geo_by = x.get("geo_by")
        if not x.get("dist_m") and addr:
            g = G.geocode(str(addr))
            if g:
                dist = round(G.hav(g[0], g[1], G.CLAT, G.CLON))
                geo_by = g[2]
        form = fields.get("型態") or fields.get("房屋形態") or ""
        rec = {"pk": pk, "url": url, "ts": ts, "sha256": sha,
               "raw_gz": f"{RAW}/{pk}.html.gz", "raw_bytes": len(body),
               "http": r.status_code, "fields": fields,
               "tt_form": form, "dist_m_detail": dist, "geo_by_detail": geo_by,
               "snapshot": {k: x.get(k) for k in ("price", "ping", "town", "addr", "floor", "title")}}
        with open(OUT, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        with open(IDX, "a", encoding="utf-8") as f:
            f.write(json.dumps({"pk": pk, "url": url, "ts": ts, "sha256": sha,
                                "gz_bytes": len(body)}, ensure_ascii=False) + "\n")
        consec_fail = 0
        n_ok += 1
        if i < 3 or i % 20 == 0:
            print(f"[{i}] {pk} ok 型態={form} 格局={fields.get('廳房數量')}", flush=True)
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
