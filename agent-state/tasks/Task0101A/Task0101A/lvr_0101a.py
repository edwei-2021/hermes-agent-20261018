#!/usr/bin/env python3
# 0101A 實價登錄段：Ed指定中心 2km，公寓(5樓含以下無電梯)＋透天厝，近3年（1130101 起，同 1231A 口徑）
# geocode/tm2 邏輯逐字沿用 gen_report_1231a.py（已驗證）
import csv, io, json, math, re, unicodedata, zipfile
from pathlib import Path

SEASON_DIR = "/mnt/d/h-data/lvr-cache/season"
DOOR = "/mnt/d/h-data/geo/tn_doorplate.csv"
CLAT, CLON = 22.998962713851007, 120.21717083573968
R = 2000
CUTOFF = "1130101"
TASK = Path.home() / "Task0101A"

_m = math
A_, RF = 6377397.155, 299.1528128
f_ = 1 / RF; b_ = A_ * (1 - f_); e2 = 2 * f_ - f_ * f_
e1 = (1 - (1 - e2) ** 0.5) / (1 + (1 - e2) ** 0.5); K0 = 0.9998
def tm2_to_ll(x, y):
    M = y / K0; mu = M / (A_ * (1 - e2 / 4 - 3 * e2**2 / 64 - 5 * e2**3 / 256))
    phi1 = (mu + (3*e1/2 - 27*e1**3/32)*_m.sin(2*mu) + (21*e1**2/16 - 55*e1**4/32)*_m.sin(4*mu) + (151*e1**3/96)*_m.sin(6*mu))
    C1 = e2/(1-e2)*_m.cos(phi1)**2; T1 = _m.tan(phi1)**2
    N1 = A_/ (1 - e2*_m.sin(phi1)**2)**0.5; R1 = A_*(1-e2)/(1-e2*_m.sin(phi1)**2)**1.5
    D = (x - 250000)/(N1*K0)
    lat = phi1 - (N1*_m.tan(phi1)/R1)*(D**2/2 - (5+3*T1+10*C1-4*C1**2-9*e2)*D**4/24)
    lon = _m.radians(121) + (D - (1+2*T1+C1)*D**3/6)/_m.cos(phi1)
    return _m.degrees(lat), _m.degrees(lon)
def norm(s):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(s))) if s else ""
def hav(lat1, lon1, lat2, lon2):
    Rm = 6371000.0; p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2-lat1), math.radians(lon2-lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*Rm*math.asin(min(1.0, a)**0.5)
lane_pts, door_pts, street_pts = {}, {}, {}
with open(DOOR, encoding="utf-8-sig") as fh:
    for row in csv.DictReader(fh):
        try: x = float(row["橫座標[E 坐標]"]); y = float(row["縱座標[N 坐標]"])
        except (ValueError, TypeError): continue
        road = norm(row["街路段"]); lane = norm(row["巷"]); nong = norm(row["弄"]); hao = norm(row["號"])
        la, lo = tm2_to_ll(x, y)
        if not (22.6 < la < 23.6 and 119.7 < lo < 120.8): continue
        lane_pts.setdefault((road, lane), []).append((la, lo))
        if nong: lane_pts.setdefault((road, lane + nong), []).append((la, lo))
        street_pts.setdefault(road, []).append((la, lo))
        if hao:
            h = re.sub(r"[號之].*$", "", hao.replace("之", ""))
            door_pts.setdefault((road, lane, h), (la, lo))
def _cluster_avg(pts):
    seed = min(pts, key=lambda p: hav(CLAT, CLON, p[0], p[1]))
    grp = [p for p in pts if hav(seed[0], seed[1], p[0], p[1]) <= 1500.0]
    return (sum(p[0] for p in grp)/len(grp), sum(p[1] for p in grp)/len(grp)) if grp else None
def geocode(addr):
    a = norm(addr); a = re.sub(r"^[臺台]南市", "", a); a = re.sub(r"^[^\d]{1,6}區", "", a); a = re.sub(r"^[-—\s]+", "", a)
    rm = re.match(r"^(.+?(?:路|街|大道))(一段|二段|三段|四段)?(.*)$", a)
    if not rm: return None
    road = rm.group(1) + (rm.group(2) or ""); rest = rm.group(3)
    lm = re.match(r"^(\d+巷)?(\d+弄)?(\d+號(?:之\d+)?)?", rest)
    lane = (lm.group(1) or "") if lm else ""; nong = (lm.group(2) or "") if lm else ""
    hao = (lm.group(3) or "") if lm else ""
    h = re.match(r"(\d+)號", hao).group(1) if hao and re.match(r"(\d+)號", hao) else ""
    if h and (road, lane, h) in door_pts: return door_pts[(road, lane, h)]
    key = (road, lane + nong) if (lane and nong) else (road, lane)
    if lane and key in lane_pts:
        r = _cluster_avg(lane_pts[key])
        if r: return r
    if road in street_pts:
        r = _cluster_avg(street_pts[road])
        if r: return r
    for suf in ("一段", "二段", "三段", "四段"):
        rk = road + suf
        if lane and (rk, lane) in lane_pts:
            r = _cluster_avg(lane_pts[(rk, lane)])
            if r: return r
        if rk in street_pts:
            r = _cluster_avg(street_pts[rk])
            if r: return r
    return None

WANT = {"公寓(5樓含以下無電梯)": "公寓", "透天厝": "透天"}
out = {"公寓": [], "透天": []}
seen = set()
seasons = ["113S1", "113S2", "113S3", "113S4", "114S1", "114S2", "114S3", "114S4",
           "115S1", "115S2", "115S3"]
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
                form = WANT.get((row.get("建物型態") or "").strip())
                if not form:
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
                lat, lon = g
                dist = hav(CLAT, CLON, lat, lon)
                if dist <= R:
                    price = float(re.sub(r"[^\d.]", "", row.get("總價元") or "0") or 0)
                    bping = area_net / 3.30579
                    out[form].append({
                        "no": no, "season": season, "addr": addr,
                        "district": row.get("鄉鎮市區"), "day": day,
                        "ping": round(bping, 1), "price_wan": round(price / 10000, 1) if price else None,
                        "uprice_wan_ping": round(price / 10000 / bping, 2) if price and bping else None,
                        "floor": norm(row.get("移轉層次")), "total_floor": norm(row.get("總樓層數")),
                        "dist_m": round(dist)})
for k in out:
    out[k].sort(key=lambda r: (-int(r["day"]),))
json.dump(out, open(TASK/"lvr_0101a.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("公寓實價=", len(out["公寓"]), "透天實價=", len(out["透天"]))
