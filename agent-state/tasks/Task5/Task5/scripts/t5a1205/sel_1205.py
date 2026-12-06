# 5A-1205 圈選：多邊形＋第一章/第二章（公設比直接值=列表ratio∪housedb direct）
import json
import os
import glob
import sqlite3

B = os.path.expanduser("~/Task5/data/t5a1205")
Z1 = [(25.066662, 121.517459), (25.066662, 121.568273), (25.031537, 121.568273), (25.031537, 121.514722)]
Z2 = [(25.031537, 121.519214), (25.031537, 121.537542), (25.025612, 121.537542), (25.025612, 121.519214)]
Z3 = [(25.02665466, 121.52205063), (25.02456935, 121.55288016), (25.01130116, 121.53719062)]

def poly_box(poly):
    lat = [p[0] for p in poly]
    lng = [p[1] for p in poly]
    return min(lat), max(lat), min(lng), max(lng)

def in_poly(lat, lng, poly):
    if len(poly) == 2:  # box (latmin,latmax,lngmin,lngmax)
        return poly[0] <= lat <= poly[1] and poly[2] <= lng <= poly[3]
    x = [p[0] for p in poly]  # lat
    y = [p[1] for p in poly]  # lng
    inside = False
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        yi, yj, xi, xj = y[i], y[j], x[i], x[j]
        if (yi > lng) != (yj > lng) and lat < (xj - xi) * (lng - yi) / (yj - yi) + xi:
            inside = not inside
    return inside

Z = {"Z1": ("box", poly_box(Z1)), "Z2": ("box", poly_box(Z2)), "Z3": ("tri", Z3)}

def in_any(lat, lng):
    for z, (kind, p) in Z.items():
        if kind == "box":
            if p[0] <= lat <= p[1] and p[2] <= lng <= p[3]:
                return z
        elif in_poly(lat, lng, p):
            return z
    return None

# 詳情
det = {}
for fp in [f"{B}/det_1205_0.jsonl", f"{B}/det_1205_1.jsonl", f"{B}/det_1205_2.jsonl"]:
    for ln in open(fp, encoding="utf-8"):
        r = json.loads(ln)
        det[int(r["id"])] = r

# 預篩欄（price/up/sec/room/street/ratio）
pre = {}
for c in json.load(open(f"{B}/pre_cand_1205.json")):
    pre[int(c["id"])] = c

# housedb 直接公設比（source_id 對 591 houseid）
con = sqlite3.connect("file:/mnt/d/h-data/housedb/houses.db?mode=ro", uri=True, timeout=30)
hb_ratio, hb_est = {}, {}
for sid, attrs in con.execute("SELECT source_id, attrs FROM listing"):
    try:
        h = int(sid)
    except Exception:
        continue
    try:
        a = json.loads(attrs or "{}")
    except Exception:
        continue
    if a.get("public_ratio"):
        hb_ratio[h] = a["public_ratio"]
    if a.get("public_ratio_est"):
        hb_est[h] = a["public_ratio_est"]
con.close()

# 補抓的 RatioRate（頁面直接值）
rr_map = {}
for fp in glob.glob(f"{B}/det_ratio_1205_*.jsonl"):
    for ln in open(fp, encoding="utf-8"):
        try:
            r = json.loads(ln)
        except Exception:
            continue
        if r.get("rr"):
            rr_map[int(r["id"])] = r["rr"]

def f(x, d=0.0):
    try:
        return float(str(x).replace(",", ""))
    except Exception:
        return d

def ratio_pct(hid):
    """直接值：%數（RatioRate ∪ housedb direct）；推定標 'est' 僅參考。"""
    rr = rr_map.get(hid)
    if rr:
        return f(rr.replace("%", "")), "page"
    if hid in hb_ratio:
        return round(hb_ratio[hid] * 100, 1), "housedb"
    if hid in hb_est:
        return round(hb_est[hid] * 100, 1), "est"
    return None, None

sel = []
geo_missing = 0
for hid, d in det.items():
    it = pre.get(hid)
    if not it:
        continue
    if not d.get("lat"):
        geo_missing += 1
        continue
    zone = in_any(d["lat"], d["lng"])
    if not zone:
        continue
    pr, src = ratio_pct(hid)
    floor = d.get("floor") or ""
    mfl = [int(x) for x in __import__("re").findall(r"(\d+)F", floor)]
    fl_now = mfl[0] if mfl else None
    total_f = mfl[1] if len(mfl) > 1 else None
    elev = bool(d.get("elev_bff"))
    import re as _re
    mr = _re.search(r"(\d+)房", str(it.get("room") or ""))
    room_n = int(mr.group(1)) if mr else 0
    sel.append({
        "id": hid, "zone": zone, "price": it["price"], "up": it["up"],
        "qz": d.get("qz"), "td": d.get("td"), "sec": it["sec"],
        "street": it.get("street"), "addr": d.get("addr"), "name": d.get("community"),
        "shape": d.get("shape"), "purpose": d.get("purpose"),
        "age": d.get("age"), "floor": floor, "fl": fl_now, "tf": total_f,
        "room": room_n, "room_txt": it.get("room"), "is_renting": d.get("is_renting"),
        "elev": elev,
        "ratio": pr, "ratio_src": src, "lat": d["lat"], "lng": d["lng"],
        "posttime": it.get("posttime"), "state": d.get("state"),
        "title": it.get("title"),
    })

json.dump(sel, open(f"{B}/sel_1205.json", "w"), ensure_ascii=False, indent=1)
from collections import Counter
zc = Counter(s["zone"] for s in sel)
print(f"入框 {len(sel)}（無座標跳過 {geo_missing}）：{dict(zc)}")
direct = [s for s in sel if s["ratio_src"] in ("page", "housedb")]
est = [s for s in sel if s["ratio_src"] == "est"]
print(f"直接公設比 {len(direct)}；推定 {len(est)}；無 {len(sel)-len(direct)-len(est)}")

# 第一章 v6.1：公寓、無電梯、2-4樓(含1樓? v6.1=1-3樓)、≥20坪、≤115萬、總價≤3000萬
c1 = [s for s in sel if (s["shape"] or "") == "公寓"
      and s["up"] and s["up"] <= 115 and (s["qz"] or 0) >= 20 and s["fl"] and 1 <= s["fl"] <= 3]
# 第二章：電梯建築、>15坪、2房以上、直接公設比≤20%
c2 = [s for s in sel if s["up"] and s["up"] <= 115 and (s["qz"] or 0) > 15
      and (s["room"] or 0) >= 2 and s["ratio"] is not None and s["ratio_src"] in ("page", "housedb")
      and s["ratio"] <= 20 and (s["shape"] or "") != "公寓"]
print(f"第一章(粗) {len(c1)}；第二章(直接公設比≤20%) {len(c2)}")
json.dump({"A": c1, "B": c2}, open(f"{B}/chap_1205.json", "w"), ensure_ascii=False, indent=1)
z1c = Counter(s["zone"] for s in c1)
z2c = Counter(s["zone"] for s in c2)
print("第一章分區:", dict(z1c), "第二章分區:", dict(z2c))
