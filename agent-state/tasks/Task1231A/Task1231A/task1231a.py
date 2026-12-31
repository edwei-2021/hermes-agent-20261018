# 任務1231A 主腳本：台南市勝利路206巷83號為中心 3km（模板=1229A）
# A) 掛牌在售公寓：無電梯代理、本楼層≤4（t03_591phone 12-31 手機快照）——無坪數過濾（Ed 1231A 未指定）
# B) 實價登錄公寓：官方「公寓(5樓含以下無電梯)」、近3年（lvr-cache 113S1~115S3）——無坪數過濾
# C) 租盤（整層池近似公寓套房；套房正軌 category 掃描後續補，此旗 unconfirmed）
import csv, io, json, math, re, sqlite3, unicodedata, zipfile
from pathlib import Path

OUT = Path.home() / "Task1231A"
OUT.mkdir(exist_ok=True)
DOOR = "/mnt/d/h-data/geo/tn_doorplate.csv"
POOLS = "/mnt/d/h-data/datacore/pools"
SEASON_DIR = "/mnt/d/h-data/lvr-cache/season"

import math as _m
A, RF = 6377397.155, 299.1528128
f = 1 / RF
b = A * (1 - f)
e2 = 2 * f - f * f
e1 = (1 - (1 - e2) ** 0.5) / (1 + (1 - e2) ** 0.5)
K0 = 0.9998
def tm2_to_ll(x, y):
    M = y / K0
    mu = M / (A * (1 - e2 / 4 - 3 * e2**2 / 64 - 5 * e2**3 / 256))
    phi1 = (mu + (3 * e1 / 2 - 27 * e1**3 / 32) * _m.sin(2 * mu)
            + (21 * e1**2 / 16 - 55 * e1**4 / 32) * _m.sin(4 * mu)
            + (151 * e1**3 / 96) * _m.sin(6 * mu))
    C1 = e2 / (1 - e2) * _m.cos(phi1) ** 2
    T1 = _m.tan(phi1) ** 2
    N1 = A / (1 - e2 * _m.sin(phi1) ** 2) ** 0.5
    R1 = A * (1 - e2) / (1 - e2 * _m.sin(phi1) ** 2) ** 1.5
    D = (x - 250000) / (N1 * K0)
    lat = phi1 - (N1 * _m.tan(phi1) / R1) * (
        D**2 / 2 - (5 + 3 * T1 + 10 * C1 - 4 * C1**2 - 9 * e2 / (1 - e2)) * D**4 / 24)
    lon = _m.radians(121) + (D - (1 + 2 * T1 + C1) * D**3 / 6) / _m.cos(phi1)
    return _m.degrees(lat), _m.degrees(lon)

def norm(s):
    if not s:
        return ""
    s = unicodedata.normalize("NFKC", str(s))
    return re.sub(r"\s+", "", s)

def hav(lat1, lon1, lat2, lon2):
    # 標準 Haversine（12-31 教訓：舊式漏 (sin dl/2)^2、把 cos φ 直接加進 a，
    # 同城誤差數 km、跨城誤差上萬 km，1229A 距離欄因此全部失真待修）
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(min(1.0, a) ** 0.5)

lane_pts, door_pts = {}, {}
street_pts = {}
with open(DOOR, encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        try:
            x = float(row["橫座標[E 坐標]"]); y = float(row["縱座標[N 坐標]"])
        except (ValueError, TypeError):
            continue
        road = norm(row["街路段"]); lane = norm(row["巷"])
        nong = norm(row["弄"]); hao = norm(row["號"])
        lat, lon = tm2_to_ll(x, y)
        if not (22.6 < lat < 23.6 and 119.7 < lon < 120.8):
            continue  # 排除非台南範圍/異常值（NaN 防護）
        lane_pts.setdefault((road, lane), []).append((lat, lon))
        if nong:
            lane_pts.setdefault((road, lane + nong), []).append((lat, lon))
        street_pts.setdefault(road, []).append((lat, lon))
        if hao:
            h = re.sub(r"[號之].*$", "", hao.replace("之", ""))
            door_pts.setdefault((road, lane, h), (lat, lon))

def _cluster_avg(pts, ref_lat, ref_lon, rad=1500.0):
    """取距參考點最近的門牌為種子，聚 1.5km 內同段點求平均（同名路段跨區消歧，
    12-31 教訓：street_avg 全段平均曾被善化同名人權路拉走 10km）。"""
    if not pts:
        return None
    seed = min(pts, key=lambda p: hav(ref_lat, ref_lon, p[0], p[1]))
    grp = [p for p in pts if hav(seed[0], seed[1], p[0], p[1]) <= rad]
    lat = sum(p[0] for p in grp) / len(grp)
    lon = sum(p[1] for p in grp) / len(grp)
    return lat, lon, len(grp)

def geocode(addr):
    a = norm(addr)
    a = re.sub(r"^[臺台]南市", "", a)
    a = re.sub(r"^[^\d]{1,6}區", "", a)
    road_m = re.match(r"^(.+?(?:路|街|大道))(一段|二段|三段|四段)?(.*)$", a)
    if not road_m:
        return None
    road = road_m.group(1) + (road_m.group(2) or "")
    rest = road_m.group(3)
    lm = re.match(r"^(\d+巷)?(\d+弄)?(\d+號(?:之\d+)?)?", rest)
    lane = (lm.group(1) or "") if lm else ""
    nong = (lm.group(2) or "") if lm else ""
    hao = (lm.group(3) or "") if lm else ""
    h = re.match(r"(\d+)號", hao).group(1) if hao and re.match(r"(\d+)號", hao) else ""
    if h and (road, lane, h) in door_pts:
        lat, lon = door_pts[(road, lane, h)]
        return lat, lon, f"door:{road}{lane} {h}號"
    key = (road, lane + nong) if (lane and nong) else (road, lane)
    if lane and key in lane_pts:
        r = _cluster_avg(lane_pts[key], CLAT, CLON)
        if r:
            return r[0], r[1], f"lane:{road}{lane}{nong}({r[2]}牌)"
    if road in street_pts:
        r = _cluster_avg(street_pts[road], CLAT, CLON)
        if r:
            return r[0], r[1], f"street:{road}({r[2]}牌)"
    for suf in ("一段", "二段", "三段", "四段"):
        rk = road + suf
        if lane and (rk, lane + nong) in lane_pts:
            r = _cluster_avg(lane_pts[(rk, lane + nong)], CLAT, CLON)
            if r:
                return r[0], r[1], f"lane:{rk}{lane}{nong}({r[2]}牌)"
        if lane and (rk, lane) in lane_pts:
            r = _cluster_avg(lane_pts[(rk, lane)], CLAT, CLON)
            if r:
                return r[0], r[1], f"lane:{rk}{lane}({r[2]}牌)"
        if rk in street_pts:
            r = _cluster_avg(street_pts[rk], CLAT, CLON)
            if r:
                return r[0], r[1], f"street:{rk}({r[2]}牌)"
    return None

# ---- 中心點（門牌池 勝利路２０６巷８３號 TM2 170012.84,2545093.65，仁愛里）----
CLAT, CLON = tm2_to_ll(170012.84, 2545093.65)
print(f"CENTER 勝利路206巷83號 = ({CLAT:.6f}, {CLON:.6f})")

results = {"center": {"addr": "台南市勝利路206巷83號", "lat": CLAT, "lon": CLON},
           "sale_591": [], "lvr": [], "rent_591": [], "ungeo": []}

BAD_TITLE = re.compile(r"大樓|華廈|大廈|電梯|透天|店住|店面|-shop|商铺|車位|土地|空地|廠|辦")

con = sqlite3.connect(f"{POOLS}/t03_591phone.db", timeout=60)

# ---- A) 掛牌在售公寓（本楼層≤4；無坪數過濾）----
n_app = 0
for (p,) in con.execute("select payload from records where key not like 'rent:%'"):
    d = json.loads(p)
    if d.get("town") not in ("台南市東區", "台南市南區", "台南市中西區", "台南市北區"):
        continue
    if d.get("tx_kind") != "sale":
        continue
    title = d.get("title") or ""
    if BAD_TITLE.search(title):
        continue
    fl = norm(d.get("floor") or "")
    if "整棟" in fl:
        continue
    m = re.match(r"(\d+)(?:F\s*[~～-]\s*(\d+)F|F)?\s*/\s*(\d+)F", fl)
    if not m:
        continue
    unit_top = int(m.group(2) or m.group(1))
    total = int(m.group(3))
    if unit_top > 4 or total > 5:
        continue
    n_app += 1
    addr = d.get("address") or d.get("street") or ""
    g = geocode(addr)
    if not g:
        g = geocode(re.sub(r"[^\u4e00-\u9fff0-9]", "", title))
    if not g:
        results["ungeo"].append({"pk": d.get("pk"), "addr": addr, "title": title})
        continue
    lat, lon, meth = g
    dist = hav(CLAT, CLON, lat, lon)
    if dist <= 3000:
        results["sale_591"].append({
            "pk": d.get("pk"), "url": d.get("url"), "title": title,
            "addr": addr, "town": d.get("town"), "floor": fl, "ping": d.get("ping"),
            "price": d.get("price"), "unit_price": d.get("unit_price"),
            "houseage": d.get("houseage"), "community": d.get("community_name"),
            "dist_m": round(dist), "geo_by": meth})
results["sale_591"].sort(key=lambda r: r["dist_m"])
print(f"掛牌公寓形態符合(全市)={n_app}，3km內={len(results['sale_591'])}，無法定位={len(results['ungeo'])}")

# ---- C) 租盤（手機租盤列無 town/floor：town 由 address 前綴解析；樓層缺→待詳情補，全標 unconfirmed）----
n_rent = 0
for (p,) in con.execute("select payload from records where key like 'rent:%'"):
    d = json.loads(p)
    addr_raw = d.get("address") or ""
    dm = re.match(r"^(.+?[區鄉])", addr_raw)
    town = ("台南市" + dm.group(1)) if dm else ""
    if town not in ("台南市東區", "台南市南區", "台南市中西區", "台南市北區"):
        continue
    title = d.get("title") or ""
    if BAD_TITLE.search(title):
        continue
    road_part = re.sub(r"^[^\-—]*[\-—]", "", addr_raw) or addr_raw
    g = geocode(road_part) or geocode(re.sub(r"[^\u4e00-\u9fff0-9]", "", title))
    if not g:
        continue
    lat, lon, meth = g
    dist = hav(CLAT, CLON, lat, lon)
    if dist <= 3000:
        n_rent += 1
        results["rent_591"].append({
            "pk": d.get("pk"), "url": d.get("url"), "title": title, "addr": addr_raw,
            "town": town, "floor": None, "price": d.get("price"),
            "price_unit": d.get("price_unit"), "community": d.get("community_name"),
            "dist_m": round(dist), "geo_by": meth, "confirmed": False})
results["rent_591"].sort(key=lambda r: r["dist_m"])
print(f"租盤(整層池近似公寓套房)3km內={n_rent}（全部 unconfirmed，待詳情頁/套房類掃描）")

# ---- B) 實價：lvr-cache 近3年 公寓(5樓含以下無電梯)，無坪數過濾 ----
CUTOFF = "1130101"
seen = set()
seasons = ["113S1", "113S2", "113S3", "113S4", "114S1", "114S2", "114S3", "114S4",
           "115S1", "115S2", "115S3"]
n_lvr_app = 0
for season in seasons:
    zp = f"{SEASON_DIR}/{season}.zip"
    if not Path(zp).exists():
        print("MISSING", season); continue
    with zipfile.ZipFile(zp) as zf:
        names = [n for n in zf.namelist() if n.startswith("d_lvr_land_") and n.endswith(".csv")
                 and not re.search(r"_(build|land|park|time)\.csv$", n)]
        for n in names:
            raw = zf.read(n).decode("utf-8-sig", "replace")
            rd = csv.DictReader(io.StringIO(raw))
            cols = rd.fieldnames or []
            if "編號" not in cols:
                continue
            for row in rd:
                if (row.get("建物型態") or "").strip() != "公寓(5樓含以下無電梯)":
                    continue
                day = norm(row.get("交易年月日"))
                if not day or day < CUTOFF:
                    continue
                area = float(re.sub(r"[^\d.]", "", row.get("建物移轉總面積平方公尺") or "0") or 0)
                park = float(re.sub(r"[^\d.]", "", row.get("車位移轉總面積平方公尺") or "0") or 0)
                area_net = area - park
                if "車位" in (row.get("交易標的") or "") and "建物" not in (row.get("交易標的") or ""):
                    continue
                no = norm(row.get("編號"))
                if not no or no in seen:
                    continue
                seen.add(no)
                addr = norm(row.get("土地位置建物門牌"))
                g = geocode(addr)
                if not g:
                    continue
                lat, lon, meth = g
                dist = hav(CLAT, CLON, lat, lon)
                if dist <= 3000:
                    n_lvr_app += 1
                    price = float(re.sub(r"[^\d.]", "", row.get("總價元") or "0") or 0)
                    bping = area_net / 3.30579
                    results["lvr"].append({
                        "no": no, "season": season, "addr": addr,
                        "district": row.get("鄉鎮市區"), "day": day,
                        "ping": round(bping, 1), "price_wan": round(price / 10000, 1) if price else None,
                        "uprice_wan_ping": round(price / 10000 / bping, 2) if price and bping else None,
                        "floor": norm(row.get("移轉層次")), "total_floor": norm(row.get("總樓層數")),
                        "dist_m": round(dist)})
results["lvr"].sort(key=lambda r: (-int(r["day"])))
print(f"實價公寓(近3年)3km內={len(results['lvr'])}")

with open(OUT / "1231A_raw.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=1)
# 待補詳情清單（售：格局；租：形態確認）
with open(OUT / "need_details_sale.json", "w", encoding="utf-8") as f:
    json.dump([{"pk": r["pk"], "url": r["url"]} for r in results["sale_591"]], f, ensure_ascii=False)
print("WROTE", OUT / "1231A_raw.json", "| 售待補格局:", len(results["sale_591"]), "| 租待確認:", len(results["rent_591"]))
