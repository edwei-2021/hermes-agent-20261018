#!/usr/bin/env python3
# 0101A：手機端 sale 詳情交件收件（雙存鐵則 Ed 12-31：raw原文層＋payload全欄直通）
# 來源＝drop-repo FETCH_HEAD drop/detail-*.jsonl.gz（只收 sale.591 URL）
# 去重＝details.jsonl 已有 pk 即跳過；解析口徑＝import fetch_details_0101a.extract_all（同源不複製）
import base64
import gzip
import hashlib
import json
import os
import subprocess
import sys

TASK = os.path.expanduser("~/Task0101A")
REPO = os.path.expanduser("~/Task1222A/drop-repo")
OUT = f"{TASK}/details.jsonl"
RAWD = "/mnt/d/h-data/raw/591detail"

sys.path.insert(0, TASK)
import detail_parse as fd  # 解析正典同源

done = set()
if os.path.exists(OUT):
    txt = open(OUT, encoding="utf-8").read()  # 切行紀律：split("\n")，禁 splitlines
    for line in txt.split("\n"):
        line = line.strip()
        if not line:
            continue
        try:
            pk = json.loads(line, strict=False).get("pk")
            if pk:
                done.add(pk)
        except Exception:
            continue

files = subprocess.run(["git", "ls-tree", "-r", "--name-only", "FETCH_HEAD", "drop/"],
                       cwd=REPO, capture_output=True, text=True).stdout.split()
files = sorted(f for f in files if f.startswith("drop/detail-"))
best = {}
for f in files:
    blob = subprocess.run(["git", "show", f"FETCH_HEAD:{f}"], cwd=REPO, capture_output=True).stdout
    try:
        blob = gzip.decompress(blob)
    except OSError:
        continue
    for line in blob.decode("utf-8", "replace").split("\n"):
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line, strict=False)
        except Exception:
            continue
        if not isinstance(r, dict) or not r.get("pk"):
            continue
        if "sale.591" not in str(r.get("url", "")):
            continue
        pk = r["pk"]
        if pk not in best or r.get("ts_utc", "") > best[pk].get("ts_utc", ""):
            r["_src"] = f
            best[pk] = r

added = ok = fail = 0
for pk, r in best.items():
    if pk in done:
        continue
    http = int(r.get("http", 0) or 0)
    html = ""
    if r.get("gz_b64"):
        try:
            html = gzip.decompress(base64.b64decode(r["gz_b64"])).decode("utf-8", "replace")
        except Exception:
            pass
    ts = r.get("ts_utc", "")
    rec = {"pk": pk, "url": r.get("url"), "ts": ts, "http": http,
           "src": f"phone-a:{r.get('_src','')}"}
    if http == 200 and html:
        dday = ts[:8] or "unknown"
        os.makedirs(f"{RAWD}/{dday}", exist_ok=True)
        rawp = f"{RAWD}/{dday}/{pk}.html.gz"
        body = html.encode("utf-8")
        with gzip.open(rawp, "wb") as fh:
            fh.write(body)
        rec["raw_gz"] = rawp
        rec["raw_bytes"] = len(body)
        rec["sha256"] = hashlib.sha256(body).hexdigest()
        rec["fields"] = fd.extract_all(html)
        ok += 1
    else:
        fail += 1
    with open(OUT, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    added += 1

print(f"手機sale詳情交件 pk={len(best)} 新增={added}（200={ok} 非200={fail}）")
