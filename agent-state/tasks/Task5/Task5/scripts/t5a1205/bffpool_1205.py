"""5A-1205 池掃描（housedb 基礎輪）：591 BFF 列表 API 三多邊形行政區全量元資料。

只讀列表 JSON（不抓詳情頁）；預篩出 5A 候選（每坪≤115萬），詳情頁由後續腳本補。
輸出 ~/Task5/data/t5a1205/bff_pool_1205.json
"""
import json
import random
import sys
import time
import pathlib

sys.path.insert(0, str(pathlib.Path.home() / "HouseDB/proto/skills/real-estate/listing-db-pipeline/scripts"))
from housedb import bff591  # noqa: E402

OUT = pathlib.Path.home() / "Task5/data/t5a1205"
OUT.mkdir(parents=True, exist_ok=True)
SECTIONS = [None]  # regionid=1 全台北市（大同/大安也在三框內，逐區掃反而碎）
PAGESIZE = 33


def fetch_section(sec):
    return None  # 主迴路在下方 inline；此佔位保留供日後匯入


rng = random.uniform
all_items = []
for sec in SECTIONS:
    first_row = 0
    got_total = None
    sec_items, seen = [], set()
    base = {"regionid": "1", "type": "2", "category": "1"}
    if sec is not None:
        base["section"] = str(sec)
    while True:
        for attempt in range(3):
            try:
                got_total, buf = bff591.fetch_page(dict(base), first_row)
                break
            except Exception as e:
                print(f"sec{sec} row{first_row} retry{attempt}: {e}", flush=True)
                time.sleep(5)
        else:
            buf = []
        new = 0
        for it in buf:
            hid = it.get("houseid")
            if hid and hid not in seen:
                seen.add(hid)
                sec_items.append(it)
                new += 1
        print(f"sec{sec} row{first_row} +{new} (cum {len(sec_items)}/{got_total})", flush=True)
        if not buf or first_row + PAGESIZE >= (got_total or 0):
            break
        first_row += PAGESIZE
        time.sleep(rng(1.5, 2.5))
    all_items.extend(sec_items)
    time.sleep(rng(2, 3))

path = OUT / "bff_pool_1205.json"
path.write_text(json.dumps(all_items, ensure_ascii=False), encoding="utf-8")
print(f"列表元資料 {len(all_items)} 筆 → {path}")

# 預篩：5A 候選（中古屋、有價、每坪≤115萬）
cand = []
for it in all_items:
    if it.get("is_pro_advertisement") in ("1", 1) or it.get("embed_ad"):
        continue
    if it.get("is_newhouse"):
        continue
    up = it.get("unitprice") or 0
    price = it.get("price") or 0
    if price <= 0:
        continue
    cand.append(it)
low = [it for it in cand if 0 < (it.get("unitprice") or 9e9) <= 115]
print(f"中古屋有價 {len(cand)}；每坪≤115萬 {len(low)}")
ups = sorted(x.get("unitprice") or 0 for x in cand if x.get("unitprice"))
if ups:
    print(f"unitprice 分布: min {ups[0]} p25 {ups[len(ups)//4]} 中位 {ups[len(ups)//2]} max {ups[-1]}")
