# 台南 3km 定位鏈模組：自 task1231a.py（凍結正典）逐字抽出，參數同源。
# 供 1231A 增補（透天節）復用；若改此鏈，task1231a.py 凍結不改、以此檔為準並在其上重跑。
import csv, math, re, unicodedata

DOOR = "/mnt/d/h-data/geo/tn_doorplate.csv"
A, RF = 6377397.155, 299.1528128
f = 1 / RF
b = A * (1 - f)
e2 = 2 * f - f * f
e1 = (1 - (1 - e2) ** 0.5) / (1 + (1 - e2) ** 0.5)
K0 = 0.9998

def tm2_to_ll(x, y):
    # 逐字复制 task1231a.py 正典（TM2→WGS84，中央經線 121°E、假東 250000）
    M = y / K0
    mu = M / (A * (1 - e2 / 4 - 3 * e2**2 / 64 - 5 * e2**3 / 256))
    phi1 = (mu + (3 * e1 / 2 - 27 * e1**3 / 32) * math.sin(2 * mu)
            + (21 * e1**2 / 16 - 55 * e1**4 / 32) * math.sin(4 * mu)
            + (151 * e1**3 / 96) * math.sin(6 * mu))
    C1 = e2 / (1 - e2) * math.cos(phi1) ** 2
    T1 = math.tan(phi1) ** 2
    N1 = A / (1 - e2 * math.sin(phi1) ** 2) ** 0.5
    R1 = A * (1 - e2) / (1 - e2 * math.sin(phi1) ** 2) ** 1.5
    D = (x - 250000) / (N1 * K0)
    lat = phi1 - (N1 * math.tan(phi1) / R1) * (
        D**2 / 2 - (5 + 3 * T1 + 10 * C1 - 4 * C1**2 - 9 * e2 / (1 - e2)) * D**4 / 24)
    lon = math.radians(121) + (D - (1 + 2 * T1 + C1) * D**3 / 6) / math.cos(phi1)
    return math.degrees(lat), math.degrees(lon)

def hav(lat1, lon1, lat2, lon2):
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(min(1.0, a) ** 0.5)

def norm(s):
    s = unicodedata.normalize("NFKC", str(s))
    return re.sub(r"\s+", "", s)

# 中心點（門牌池 勝利路206巷83號 TM2 170012.84,2545093.65，仁愛里）
CLAT, CLON = tm2_to_ll(170012.84, 2545093.65)

lane_pts, door_pts, street_pts = {}, {}, {}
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
            continue
        lane_pts.setdefault((road, lane), []).append((lat, lon))
        if nong:
            lane_pts.setdefault((road, lane + nong), []).append((lat, lon))
        street_pts.setdefault(road, []).append((lat, lon))
        if hao:
            h = re.sub(r"[號之].*$", "", hao.replace("之", ""))
            door_pts.setdefault((road, lane, h), (lat, lon))

def _cluster_avg(pts, ref_lat, ref_lon, rad=1500.0):
    if not pts:
        return None
    seed = min(pts, key=lambda p: hav(ref_lat, ref_lon, p[0], p[1]))
    grp = [p for p in pts if hav(seed[0], seed[1], p[0], p[1]) <= rad]
    return (sum(p[0] for p in grp) / len(grp), sum(p[1] for p in grp) / len(grp), len(grp))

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
                return r[0], r[1], f"lane:{rk}{lane}{nong}({r[2]}牌)"
        if rk in street_pts:
            r = _cluster_avg(street_pts[rk], CLAT, CLON)
            if r:
                return r[0], r[1], f"street:{rk}({r[2]}牌)"
    return None
