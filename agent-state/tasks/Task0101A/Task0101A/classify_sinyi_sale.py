# 0101A 信義銷售圈選：中心 2km 三分類（口徑見 CLASSIFY-RULE.md）
import gzip, json, math, re
from pathlib import Path

C = (22.998962713851007, 120.21717083573968)
TASK = Path.home() / "Task0101A"
RAW = Path("/mnt/d/h-data/raw/sinyilist/20270101")

def hav(lat1, lon1, lat2, lon2):
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    x = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(x))

# 1) 站方宣告總數對帳（完整性閘）
h = gzip.open(RAW / "p1.html.gz", "rt", encoding="utf-8").read()
m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', h, re.S)
d = json.loads(m.group(1))
br = d["props"]["initialReduxState"]["buyReducer"]
hits = []
def findkeys(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(v, (int, str)) and any(t in k.lower() for t in
                    ("total", "count", "pages", "record", "amount")):
                hits.append((path + "." + k, v))
            findkeys(v, path + "." + k)
findkeys(br)
print("宣告總數相關欄:", hits[:12])

# 2) 三分類
inn, border, out, manual = [], [], [], []
seen = set()
for ln in (TASK / "sinyi_list.jsonl").read_text(encoding="utf-8").splitlines():
    it = json.loads(ln)
    pk = it.get("houseNo")
    if pk in seen:
        continue
    seen.add(pk)
    lat, lng = it.get("latitude"), it.get("longitude")
    try:
        lat, lng = float(lat), float(lng)
        bad = not (22.0 <= lat <= 27.5 and 119.0 <= lng <= 123.0)
    except (TypeError, ValueError):
        bad = True
    if bad:
        it["_why"] = "無座標或座標不可信"
        manual.append(it)
        continue
    dist = hav(lat, lng, *C)
    it["_dist"] = round(dist)
    if dist <= 1800:
        inn.append(it)
    elif dist <= 2200:
        border.append(it)
    else:
        out.append(it)

print(f"總掛牌 {len(seen)}｜範圍內(<1800m) {len(inn)}｜邊界帶(1800-2200m) {len(border)}｜"
      f"範圍外 {len(out)}｜需人工(無座標) {len(manual)}")
json.dump({"in": inn, "border": border, "manual": manual},
          open(TASK / "sinyi_filter_sale.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
# 行政區分佈 sanity（應集中東區/北區/中西區等）
from collections import Counter
c1 = Counter(str(i.get("address", ""))[3:6] for i in inn + border)
print("範圍內行政區分佈:", c1.most_common(10))
