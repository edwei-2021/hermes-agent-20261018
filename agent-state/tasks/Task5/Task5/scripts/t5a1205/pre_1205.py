"""1205 池預篩分析：讀 bff_pool_1205.json → 行政區代理 → 每坪≤115萬 候選規模。"""
import json
import os
import re

B = os.path.expanduser("~/Task5/data/t5a1205")
items = json.load(open(f"{B}/bff_pool_1205.json", encoding="utf-8"))

def f(x, d=0.0):
    try:
        return float(str(x).replace(",", ""))
    except Exception:
        return d

ZSECTIONS = {"中正區", "大同區", "中山區", "松山區", "大安區", "信義區"}
VICE = re.compile(r"店面|店辦|店住|商辦|辦公|工業|倉庫|車位|陽台外推|增建|違建|頂加")
from collections import Counter
sec_cnt = Counter(it.get("section_name") or "?" for it in items)
print("各區:", dict(sec_cnt))

cand = []
for it in items:
    if it.get("is_pro_advertisement") in ("1", 1) or it.get("embed_ad"):
        continue
    if it.get("is_newhouse"):
        continue
    if (it.get("section_name") or "") not in ZSECTIONS:
        continue
    price = f(it.get("price"))
    if price <= 0 or price > 3000:
        continue
    if VICE.search((it.get("title") or "") + " " + (it.get("street_name") or "")):
        continue
    up = f(it.get("unitprice"))
    area = f(it.get("area"))
    cand.append({"id": it.get("houseid"), "sec": it.get("section_name"),
                 "price": price, "up": up, "area": area,
                 "ratio": it.get("ratio"), "purpose": it.get("build_purpose"),
                 "room": it.get("room"), "street": it.get("street_name"),
                 "posttime": it.get("posttime"),
                 "title": (it.get("title") or "")[:30]})
low = [c for c in cand if 0 < c["up"] <= 115]
print(f"六區中古屋有價≤3000萬: {len(cand)}；每坪≤115萬: {len(low)}")
ups = sorted(c["up"] for c in cand if c["up"] > 0)
print(f"unitprice>0 {len(ups)} 筆；min {ups[0]} p25 {ups[len(ups)//4]} 中位 {ups[len(ups)//2]}")
nosec = Counter(c["sec"] for c in low)
print("低單價分區:", dict(nosec))
json.dump(cand, open(f"{B}/pre_cand_1205.json", "w"), ensure_ascii=False)
