#!/usr/bin/env python3
# 任務1231A：用升級解析回填 phone_detail.jsonl 的 fields（raw 層不動＝鐵則）
import json, gzip, re, os
OUT = os.path.expanduser("~/Task1231A")

def parse_fields(html):
    d = {}
    t = re.search(r'<title[^>]*>(.*?)</title>', html, re.S)
    if t: d["title"] = t.group(1).strip()
    md = re.search(r'name="description" content="([^"]+)"', html)
    if md:
        desc = md.group(1)
        m = re.search(r'^(台南市|台北市|新北市|桃園市|台中市|高雄市)([\u4e00-\u9fa5]{1,3}區)(.+?)出租', desc)
        if m:
            d["city"], d["town"], d["type_desc"] = m.group(1), m.group(2), m.group(3)
        m2 = re.search(r'租金([\d,]+)\s*元/月', desc)
        if m2: d["rent"] = int(m2.group(1).replace(",", ""))
        m3 = re.search(r'面積([\d.]+)\s*坪', desc)
        if m3: d["ping"] = float(m3.group(1))
        m4 = re.search(r'位於([^,，]+)', desc)
        if m4: d["loc"] = m4.group(1).strip()
    if "rent" not in d:
        m = re.search(r'"price"\s*:\s*"?([\d,]+)', html)
        if m: d["rent"] = int(m.group(1).replace(",", ""))
    if "ping" not in d:
        m = re.search(r'([\d.]+)\s*坪', html)
        if m: d["ping"] = float(m.group(1))
    if "type_desc" not in d:
        m = re.search(r'(整層住家|獨立套房|分套間|共生公寓|隔套)', html)
        if m: d["type_desc"] = m.group(1)
    return d

rows = [json.loads(l) for l in open(f"{OUT}/phone_detail.jsonl")]
n_ok = 0
for r in rows:
    p = r.get("raw_path")
    if r.get("http") == 200 and p and os.path.exists(p):
        html = gzip.open(p, "rt", encoding="utf-8", errors="replace").read()
        r["fields"] = parse_fields(html)
        if r["fields"].get("rent"): n_ok += 1
tmp = f"{OUT}/phone_detail.jsonl.tmp"
with open(tmp, "w") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
os.replace(tmp, f"{OUT}/phone_detail.jsonl")
print(f"回填完成：{len(rows)} 列，有租金 {n_ok}")

import collections
s = [r["fields"] for r in rows if r.get("fields")]
print("town 分布:", collections.Counter(x.get("town") for x in s).most_common(10))
print("type:", collections.Counter(x.get("type_desc") for x in s))
