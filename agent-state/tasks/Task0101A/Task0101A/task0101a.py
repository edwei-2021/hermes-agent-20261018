# 任務0101A（重作1231A）：成功大學（大學路1號）為中心 2km
# Ed 口徑（01-01）：透天≤1100萬（除非土地>22坪）；公寓≤900萬（除非>4衛）；
#   樓層 1~N（跨越多層）就不是公寓，歸類要查證。
# 中心定錨：OSM relation 成大 polygon center 22.9990116,120.2162155（地址=大學路1號）
#   Google Maps pin 22.9993836,120.2152799（差104m，质心vs pin 方法差）；門牌「大學路1號」點偏563m（大地號臨路角，語意不同）→取 polygon center。
import csv, json, math, re, sqlite3, unicodedata
from pathlib import Path

OUT = Path.home() / "Task0101A"
POOLS = "/mnt/d/h-data/datacore/pools"
DOOR = "/mnt/d/h-data/geo/tn_doorplate.csv"
CLAT, CLON = 22.9990116, 120.2162155
RADIUS = 2000

# ---- geo（複製自 task1231a 正典：TM2、haversine、門牌 geocode、1.5km 同名消歧）----
A, RF = 6377397.155, 299.1528128
f = 1 / RF; b = A * (1 - f); e2 = 2*f - f*f
e1 = (1-(1-e2)**0.5)/(1+(1-e2)**0.5); K0 = 0.9998
def tm2_to_ll(x, y):
    M = y / K0
    mu = M / (A*(1-e2/4-3*e2**2/64-5*e2**3/256))
    phi1 = (mu + (3*e1/2-27*e1**3/32)*math.sin(2*mu)
            + (21*e1**2/16-55*e1**4/32)*math.sin(4*mu) + (151*e1**3/96)*math.sin(6*mu))
    C1 = e2/(1-e2)*math.cos(phi1)**2; T1 = math.tan(phi1)**2
    N1 = A/(1-e2*math.sin(phi1)**2)**0.5; R1 = A*(1-e2)/(1-e2*math.sin(phi1)**2)**1.5
    D = (x-250000)/(N1*K0)
    lat = phi1-(N1*math.tan(phi1)/R1)*(D**2/2-(5+3*T1+10*C1-4*C1**2-9*e2/(1-e2))*D**4/24)
    lon = math.radians(121)+(D-(1+2*T1+C1)*D**3/6)/math.cos(phi1)
    return math.degrees(lat), math.degrees(lon)

def norm(s):
    if not s: return ""
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(s)))

def hav(lat1, lon1, lat2, lon2):
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2-lat1), math.radians(lon2-lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(min(1.0, a)**0.5)

lane_pts, door_pts, street_pts = {}, {}, {}
with open(DOOR, encoding="utf-8-sig") as fh:
    for row in csv.DictReader(fh):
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
        if nong: lane_pts.setdefault((road, lane+nong), []).append((lat, lon))
        street_pts.setdefault(road, []).append((lat, lon))
        if hao:
            h = re.sub(r"[號之].*$", "", hao.replace("之", ""))
            door_pts.setdefault((road, lane, h), (lat, lon))

def _cluster_avg(pts, ref_lat, ref_lon, rad=1500.0):
    if not pts: return None
    seed = min(pts, key=lambda p: hav(ref_lat, ref_lon, p[0], p[1]))
    grp = [p for p in pts if hav(seed[0], seed[1], p[0], p[1]) <= rad]
    return (sum(p[0] for p in grp)/len(grp), sum(p[1] for p in grp)/len(grp), len(grp))

def geocode(addr):
    a = norm(addr)
    a = re.sub(r"^[臺台]南市", "", a)
    a = re.sub(r"^[^\d]{1,6}區", "", a)
    road_m = re.match(r"^(.+?(?:路|街|大道))(一段|二段|三段|四段)?(.*)$", a)
    if not road_m: return None
    road = road_m.group(1)+(road_m.group(2) or ""); rest = road_m.group(3)
    lm = re.match(r"^(\d+巷)?(\d+弄)?(\d+號(?:之\d+)?)?", rest)
    lane = (lm.group(1) or "") if lm else ""
    nong = (lm.group(2) or "") if lm else ""
    hao = (lm.group(3) or "") if lm else ""
    h = re.match(r"(\d+)號", hao).group(1) if hao and re.match(r"(\d+)號", hao) else ""
    if h and (road, lane, h) in door_pts:
        lat, lon = door_pts[(road, lane, h)]
        return lat, lon, f"door:{road}{lane}{h}號"
    key = (road, lane+nong) if (lane and nong) else (road, lane)
    if lane and key in lane_pts:
        r = _cluster_avg(lane_pts[key], CLAT, CLON)
        if r: return r[0], r[1], f"lane:{road}{lane}{nong}({r[2]}牌)"
    if road in street_pts:
        r = _cluster_avg(street_pts[road], CLAT, CLON)
        if r: return r[0], r[1], f"street:{road}({r[2]}牌)"
    for suf in ("一段","二段","三段","四段"):
        rk = road+suf
        if lane and (rk, lane+nong) in lane_pts:
            r = _cluster_avg(lane_pts[(rk, lane+nong)], CLAT, CLON)
            if r: return r[0], r[1], f"lane:{rk}{lane}{nong}({r[2]}牌)"
        if lane and (rk, lane) in lane_pts:
            r = _cluster_avg(lane_pts[(rk, lane)], CLAT, CLON)
            if r: return r[0], r[1], f"lane:{rk}{lane}({r[2]}牌)"
        if rk in street_pts:
            r = _cluster_avg(street_pts[rk], CLAT, CLON)
            if r: return r[0], r[1], f"street:{rk}({r[2]}牌)"
    return None

# ---- 掛牌池選取（全市、不限行政區、不做形態預篩——歸類在詳情查證層做）----
BAD_TITLE = re.compile(r"車位|土地|空地|廠|倉|墓|農舍")
con = sqlite3.connect(f"{POOLS}/t03_591phone.db", timeout=60)
rows, ungeo = [], []
n_sale = 0
for (p,) in con.execute("select payload from records"):
    d = json.loads(p)
    if d.get("tx_kind") != "sale":  # 池含租盤(前綴rent:)，只取售
        continue
    if d.get("city") != "台南市":
        continue
    title = d.get("title") or ""
    if BAD_TITLE.search(title):
        continue
    n_sale += 1
    addr = d.get("address") or d.get("street") or ""
    g = geocode(addr) or geocode(re.sub(r"[^\u4e00-\u9fff0-9]", "", title))
    if not g:
        ungeo.append({"pk": d.get("pk"), "addr": addr, "title": title})
        continue
    lat, lon, meth = g
    dist = hav(CLAT, CLON, lat, lon)
    if dist <= RADIUS:
        rows.append({"pk": d.get("pk"), "url": d.get("url"), "title": title,
                     "addr": addr, "town": d.get("town"), "floor": norm(d.get("floor")),
                     "prop_form": d.get("prop_form") or d.get("use") or "",
                     "ping": d.get("ping"), "price": d.get("price"),
                     "unit_price": d.get("unit_price"), "houseage": d.get("houseage"),
                     "community": d.get("community_name"),
                     "dist_m": round(dist), "geo_by": meth})
rows.sort(key=lambda r: r["dist_m"])
print(f"池內在售={n_sale} 2km內={len(rows)} 無法定位={len(ungeo)}")

# 樓層解析：1F / 1F~3F／5F 等
def parse_floor(fl):
    m = re.match(r"(\d+)(?:F\s*[~～-]\s*(\d+)F?)?\s*F?\s*/\s*(\d+)F", fl or "")
    if not m: return None
    lo = int(m.group(1)); hi = int(m.group(2) or m.group(1)); total = int(m.group(3))
    return lo, hi, total

multi = [r for r in rows if (pf := parse_floor(r["floor"])) and pf[0] != pf[1]]
print(f"2km內跨層(1~N)物件={len(multi)}（必非公寓，歸透天/其他查證）")

with open(OUT/"0101A_pool.json", "w", encoding="utf-8") as fh:
    json.dump({"center": {"addr": "成功大學(大學路1號)", "lat": CLAT, "lon": CLON,
               "anchor_src": "OSM relation center; Google pin差104m; 門牌點563m(大地號角)"},
               "radius_m": RADIUS, "rows": rows, "ungeo": ungeo}, fh, ensure_ascii=False, indent=1)

# 詳情快取覆蓋檢查
have = set()
for fp in [OUT.parent/"Task1231A/details_sale.jsonl", OUT.parent/"Task1231A/tt_details.jsonl",
           OUT.parent/"Task1231A/phone_detail.jsonl"]:
    if fp.exists():
        for ln in open(fp, encoding="utf-8"):
            try: have.add(str(json.loads(ln).get("pk")))
            except Exception: pass
need = [r for r in rows if str(r["pk"]) not in have]
print(f"詳情快取已有={len(rows)-len(need)} 待抓={len(need)}")
with open(OUT/"need_details.json", "w", encoding="utf-8") as fh:
    json.dump(need, fh, ensure_ascii=False, indent=1)
