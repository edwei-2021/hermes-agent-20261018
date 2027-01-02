#!/usr/bin/env python3
# 任務1231A：手機端 detail 交件收件（雙存鐵則：raw原文層＋結構化payload全欄位）
import json, os, re, base64, gzip, subprocess, sys

REPO = os.path.expanduser("~/Task1222A/drop-repo")
OUT  = os.path.expanduser("~/Task1231A")
RAW  = f"{OUT}/phone_detail_raw"
os.makedirs(RAW, exist_ok=True)

# 1) 讀交件（取全部 detail 輪次，同 pk 以最新 ts 為準）
files = subprocess.run(["git","ls-tree","-r","--name-only","FETCH_HEAD","drop/"],
                       cwd=REPO, capture_output=True, text=True).stdout.split()
files = sorted(f for f in files if f.startswith("drop/detail-"))
best = {}
for f in files:
    blob = subprocess.run(["git","show",f"FETCH_HEAD:{f}"], cwd=REPO, capture_output=True).stdout
    try:
        blob = gzip.decompress(blob)  # 交件檔本體＝gz 壓縮
    except OSError:
        pass  # 非 gz（probe meta 等）直接當文字
    for line in blob.decode("utf-8","replace").split("\n"):
        line = line.strip()
        if not line: continue
        try: r = json.loads(line, strict=False)
        except Exception: continue
        if not isinstance(r, dict): continue
        pk = r.get("pk")
        if pk and (pk not in best or r.get("ts_utc","") > best[pk].get("ts_utc","")):
            r["_src"] = f
            best[pk] = r
print(f"交件 pk 數: {len(best)}")

def parse_fields(html):
    """從591詳情頁抽關鍵欄（能抽多少抽多少，raw全留＝鐵則保底）"""
    d = {}
    t = re.search(r'<title[^>]*>(.*?)</title>', html, re.S)
    if t: d["title"] = t.group(1).strip()
    m = re.search(r'class="price"[^>]*>.*?([\d,.]+)\s*<', html, re.S)
    if m: d["price_raw"] = m.group(1)
    for key, pat in [("town", r'"town":"([^"]+)"'), ("street", r'"street":"([^"]+)"'),
                     ("section", r'"section":"([^"]+)"'), ("floor", r'"floor":"?([^",]+)"?'),
                     ("building", r'"building_name":"([^"]+)"'), ("totalfloor", r'"total_floor":"?([^",]+)"?')]:
        mm = re.search(pat, html)
        if mm: d[key] = mm.group(1)
    mm = re.search(r'(整層住家|獨立套房|分套間|共生公寓|隔套)', html)
    if mm: d["type_desc"] = mm.group(1)
    mm = re.search(r'([\d.]+)\s*坪', html)
    if mm: d["ping"] = float(mm.group(1))
    return d

# 2) 雙存落地
jsonl = f"{OUT}/phone_detail.jsonl"
done_pks = set()
if os.path.exists(jsonl):
    for line in open(jsonl):
        try: done_pks.add(str(json.loads(line)["pk"]))
        except Exception: pass
n_new = n_raw = 0
with open(jsonl, "a") as fh:
    for pk, r in sorted(best.items()):
        if str(pk) in done_pks: continue
        row = {k: v for k, v in r.items() if k != "gz_b64"}
        row["payload_keys_passthrough"] = sorted(r.keys())
        b64 = r.get("gz_b64")
        if b64 and r.get("http") == 200:
            try:
                html = gzip.decompress(base64.b64decode(b64)).decode("utf-8","replace")
                rp = f"{RAW}/{pk}.html.gz"
                with open(rp, "wb") as f2: f2.write(gzip.compress(html.encode("utf-8")))
                row["raw_path"] = rp
                row["raw_bytes"] = len(html)
                row["fields"] = parse_fields(html)
                n_raw += 1
            except Exception as e:
                row["raw_err"] = f"{type(e).__name__}:{e}"[:120]
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        n_new += 1
print(f"新增 {n_new} 列（raw原文 {n_raw} 份入 {RAW}/）→ {jsonl}")
from collections import Counter
codes = Counter()
for line in open(jsonl):
    try: codes[json.loads(line).get("http")] += 1
    except Exception: pass
print("全庫 codes:", dict(codes))
