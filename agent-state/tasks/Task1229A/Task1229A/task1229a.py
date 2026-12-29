# 任務1229A 主腳本：台南東區大同路一段329巷12號為中心 3km
# A) 掛牌在售公寓：無電梯、樓層≤4、≥20坪（t03_591phone 12-28手機快照，Ed准用舊池）
# B) 實價登錄公寓：官方「公寓(5樓含以下無電梯)」、登記坪≥21、近3年（lvr-cache 113S1~115S3）
import csv
import io
import json
import math
import re
import sqlite3
import unicodedata
import zipfile
from pathlib import Path

OUT = Path.home() / "Task1229A"
OUT.mkdir(exist_ok=True)
DOOR = "/mnt/d/h-data/geo/tn_doorplate.csv"
POOLS = "/mnt/d/h-data/datacore/pools"
SEASON_DIR = "/mnt/d/h-data/lvr-cache/season"

# ---- TM2 -> WGS84（本門牌池實證：N＝弧長、E 含 FE250000；不用 pyproj 的 FN 定義）----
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
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(a ** 0.5)

# ---- 門牌索引：巷級均值 + 號級點 ----
lane_pts, door_pts = {}, {}
street_pts = {}
with open(DOOR, encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        try:
            x = float(row["橫座標[E 坐標]"]); y = float(row["縱座標[N 坐標]"])
        except (ValueError, TypeError):
            continue
        dist = norm(row["村里"])[:0]  # unused
        road = norm(row["街路段"]); lane = norm(row["地區"]) + norm(row["巷"]) if False else norm(row["巷"])
        nong = norm(row["弄"]); hao = norm(row["號"])
        lat, lon = tm2_to_ll(x, y)
        roadkey = road  # e.g. 大同路一段
        lanekey = (road, lane)
        lane_pts.setdefault(lanekey, []).append((lat, lon))
        if nong:
            lane_pts.setdefault((road, lane + nong), []).append((lat, lon))
        skey = road
        street_pts.setdefault(skey, []).append((lat, lon))
        if hao:
            h = re.sub(r"[號之].*$", "", hao.replace("之", ""))
            door_pts.setdefault((road, lane, h), (lat, lon))

def geocode(addr):
    """回傳 (lat, lon, method)；解析 路段＋巷(弄)(＋號)。"""
    a = norm(addr)
    a = re.sub(r"^[臺台]南市", "", a)
    a = re.sub(r"^[^\d]{1,6}區", "", a)
    m = re.search(r"(路|街|大道|巷|弄)", a)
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
    if lane and key in lane_pts and len(lane_pts[key]) >= 2:
        pts = lane_pts[key]
        lat = sum(p[0] for p in pts) / len(pts); lon = sum(p[1] for p in pts) / len(pts)
        return lat, lon, f"lane_avg:{road}{lane}{nong}({len(pts)}牌)"
    if lane and key in lane_pts:
        lat, lon = lane_pts[key][0]
        return lat, lon, f"lane1:{road}{lane}{nong}"
    if road in street_pts:
        pts = street_pts[road]
        lat = sum(p[0] for p in pts) / len(pts); lon = sum(p[1] for p in pts) / len(pts)
        return lat, lon, f"street_avg:{road}({len(pts)}牌)"
    # 無段名回退：逐段找（591 常寫「府前路235巷」漏段）
    for suf in ("一段", "二段", "三段", "四段"):
        rk = road + suf
        if lane:
            if (rk, lane + nong) in lane_pts and len(lane_pts[(rk, lane + nong)]) >= 2:
                pts = lane_pts[(rk, lane + nong)]
                lat = sum(p[0] for p in pts) / len(pts); lon = sum(p[1] for p in pts) / len(pts)
                return lat, lon, f"lane_avg:{rk}{lane}{nong}({len(pts)}牌)"
            if (rk, lane) in lane_pts and len(lane_pts[(rk, lane)]) >= 2:
                pts = lane_pts[(rk, lane)]
                lat = sum(p[0] for p in pts) / len(pts); lon = sum(p[1] for p in pts) / len(pts)
                return lat, lon, f"lane_avg:{rk}{lane}({len(pts)}牌)"
        if rk in street_pts:
            pts = street_pts[rk]
            lat = sum(p[0] for p in pts) / len(pts); lon = sum(p[1] for p in pts) / len(pts)
            return lat, lon, f"street_avg:{rk}({len(pts)}牌)"
    return None

# ---- 中心點（門牌池 大同路一段329巷12號 169276.82,2542482.22）----
CLAT, CLON = tm2_to_ll(169276.82, 2542482.22)
print(f"CENTER 大同路一段329巷12號 = ({CLAT:.6f}, {CLON:.6f})")

results = {"center": {"addr": "台南市東區大同里 大同路一段329巷12號", "lat": CLAT, "lon": CLON},
           "sale_591": [], "lvr": [], "ungeo": []}

# ---- A) 掛牌：t03_591phone 台南售（手機池無形態欄→公寓口徑代理：總樓層≤5、無電梯標題詞、非整棟）----
BAD_TITLE = re.compile(r"大樓|華廈|大廈|電梯|透天|店住|店面|-shop|商铺|車位|土地|空地|廠|辦")
con = sqlite3.connect(f"{POOLS}/t03_591phone.db", timeout=60)
n_app = 0
for (p,) in con.execute("select payload from records"):
    d = json.loads(p)
    # town 白名單：3km 圈只可能跨東/南/中西/北四區（安南/安平/永康邊界皆>3km）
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
    if unit_top > 4 or total > 5:  # 591「公寓」≒5樓含以下無電梯；本楼層≤4
        continue
    ping = d.get("ping") or 0
    if float(ping) < 20:
        continue
    n_app += 1
    addr = d.get("address") or d.get("street") or ""
    g = geocode(addr)
    if not g:
        g = geocode(re.sub(r"[^\u4e00-\u9fff0-9]", "", d.get("title") or ""))
    if not g:
        results["ungeo"].append({"pk": d.get("pk"), "addr": addr, "title": d.get("title")})
        continue
    lat, lon, meth = g
    dist = hav(CLAT, CLON, lat, lon)
    if dist <= 3000:
        results["sale_591"].append({
            "pk": d.get("pk"), "url": d.get("url"), "title": d.get("title"),
            "addr": addr, "town": d.get("town"), "floor": fl, "ping": ping,
            "price": d.get("price"), "unit_price": d.get("unit_price"),
            "houseage": d.get("houseage"), "community": d.get("community_name"),
            "dist_m": round(dist), "geo_by": meth})
results["sale_591"].sort(key=lambda r: r["dist_m"])
print(f"掛牌公寓(全市)符合形態樓層坪數={n_app}，3km內={len(results['sale_591'])}，無法定位={len(results['ungeo'])}")

# ---- B) 實價：lvr-cache 113S1..115S3 s_（台南市）----
import time
CUTOFF = "1130101"  # 近3年（今日115/12/28，112S4交易均早於113年，邊界忽略）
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
                print(season, n, "no 編號 col:", cols[:5]); continue
            for row in rd:
                if (row.get("建物型態") or "").strip() != "公寓(5樓含以下無電梯)":
                    continue
                day = norm(row.get("交易年月日"))
                if not day or day < CUTOFF:
                    continue
                area = float(re.sub(r"[^\d.]", "", row.get("建物移轉總面積平方公尺") or "0") or 0)
                park = float(re.sub(r"[^\d.]", "", row.get("車位移轉總面積平方公尺") or "0") or 0)
                area_net = area - park  # 登記坪以扣車位後為準
                if area_net < 69.33:  # 21坪
                    continue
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
print(f"實價公寓符合(近3年全市21坪+)3km內={len(results['lvr'])}")

with open(OUT / "1229A_raw.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=1)
print("WROTE", OUT / "1229A_raw.json")
