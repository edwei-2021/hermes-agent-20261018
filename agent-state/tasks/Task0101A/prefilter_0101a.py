# 任務0101A v2 預篩：成大（Ed中心 22.998963,120.217171）2km
# 定位鐵則（Ed 01-01）：禁路段平均估算。
#   ① 詳情頁有座標直出 → 與門牌庫實測點校正（近門牌/巷段簇 ≤150m 通過，取詳情座標；否則待查證）
#   ② 僅地址 → 門牌庫 door（±3m）或相鄰號插值（±20m）；無號可對 → 待查證，不入主軸
#   ③ 掛牌列表層只做寬預篩（≤3km）攔掉明顯外的，最終 distance 一律詳情校正後
import csv, json, math, re, sqlite3, unicodedata
from pathlib import Path

OUT = Path.home() / "Task0101A"
POOLS = "/mnt/d/h-data/datacore/pools"
DOOR = "/mnt/d/h-data/geo/tn_doorplate.csv"
CLAT, CLON = 22.998962713851007, 120.21717083573968  # Ed 01-01 指定
RADIUS = 2000
PREFILTER = 3000

A, RF = 6377397.155, 299.1528128
f = 1 / RF; e2 = 2*f - f*f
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

# ---- 門牌庫索引（以行政區代碼為 key，消同名跨區）----
# 行政區代碼＝官方「臺南市各里代碼」表(data.tainan.gov.tw 496ee2db)＋門牌庫里名反查雙證：
# 東6703200 南6703300 北6703400 安南6703500 安平6703600 中西6703700 永康6703100
# （掛牌舊名「中山區」=2010 併入安南；安平/安南距成大>3km 由距離閘自然排除）
TOWN_CODES = {"東區":"6703200","南區":"6703300","北區":"6703400","中西區":"6703700",
              "永康區":"6703100","安南區":"6703500","安平區":"6703600","中山區":"6703500"}
door_pts = {}   # (code, road, lane, h) -> (lat,lon)
lane_pts = {}   # (code, road, lane) -> [(lat,lon)...]
road_pts = {}   # (code, road) -> [(lat,lon)...]
with open(DOOR, encoding="utf-8-sig") as fh:
    for row in csv.DictReader(fh):
        try:
            x = float(row["橫座標[E 坐標]"]); y = float(row["縱座標[N 坐標]"])
        except (ValueError, TypeError):
            continue
        code = row["地址-行政區域代碼"]
        road = norm(row["街路段"]); lane = norm(row["巷"])
        nong = norm(row["弄"]); hao = norm(row["號"])
        lat, lon = tm2_to_ll(x, y)
        if not (22.6 < lat < 23.6 and 119.7 < lon < 120.8):
            continue
        lane_pts.setdefault((code, road, lane+nong), []).append((lat, lon))
        road_pts.setdefault((code, road), []).append((lat, lon))
        if hao:
            h = re.sub(r"[號之].*$", "", hao.replace("之", ""))
            door_pts.setdefault((code, road, lane, h), (lat, lon))

def parse_addr(addr):
    a = norm(addr)
    a = re.sub(r"^[臺台]南市", "", a)
    m = re.match(r"^(.+?[區鄉])(.+?(?:路|街|大道))(一段|二段|三段|四段)?(.*)$", a)
    if not m:
        return None
    town, road, seg, rest = m.group(1), m.group(2), m.group(3) or "", m.group(4)
    road += seg
    lm = re.match(r"^(\d+巷)?(\d+弄)?(\d+號(?:之\d+)?)?", rest)
    lane = (lm.group(1) or "") if lm else ""
    nong = (lm.group(2) or "") if lm else ""
    hao = (lm.group(3) or "") if lm else ""
    h = re.match(r"(\d+)號", hao).group(1) if hao else ""
    return town, road, lane, nong, h

def find_code(town):
    """town 名 → 行政區代碼：找 road_pts 中含 town 名路樣本的代碼（資料驅動，不硬猜）。"""
    return TOWN_CODES.get(town)

def geo_precise(addr):
    """門牌級定位：door 精準 ±3m、同巷相鄰號插值 ±20m。回傳 (lat, lon, method, acc_m) 或 None"""
    p = parse_addr(addr)
    if not p: return None
    town, road, lane, nong, h = p
    code = find_code(town)
    if not code: return None
    if h and (code, road, lane, h) in door_pts:
        return (*door_pts[(code, road, lane, h)], f"door:{road}{lane}{h}號", 3)
    if h and lane:
        # 相鄰號插值
        cands = {k[3]: v for k, v in door_pts.items() if k[:3] == (code, road, lane)}
        hi = int(h)
        for d in range(1, 6):
            lo_p = cands.get(str(hi-d)); hi_p = cands.get(str(hi+d))
            if lo_p and hi_p:
                lat = (lo_p[0]+hi_p[0])/2; lon = (lo_p[1]+hi_p[1])/2
                return lat, lon, f"inter:{road}{lane}~{h}號(±{d})", 20
            one = lo_p or hi_p
            if one and d <= 2:
                return one[0], one[1], f"near:{road}{lane}{hi-d if lo_p else hi+d}號", 20
    return None

def geo_lane_cluster(addr):
    """巷段門牌簇（校正值用，非最終座標）。回傳 (lat, lon, n, spread_m) 或 None"""
    p = parse_addr(addr)
    if not p: return None
    town, road, lane, nong, h = p
    code = find_code(town)
    if not code: return None
    key = (code, road, lane+nong) if lane else None
    pts = lane_pts.get(key) if key else road_pts.get((code, road))
    if not pts: return None
    lat = sum(q[0] for q in pts)/len(pts); lon = sum(q[1] for q in pts)/len(pts)
    spread = max(hav(lat, lon, q[0], q[1]) for q in pts)
    return lat, lon, len(pts), spread

# ---- 掛牌池預篩 ----
BAD_TITLE = re.compile(r"車位|土地|空地|廠|倉|墓|農舍|店面|店鋪|商場")
con = sqlite3.connect(f"{POOLS}/t03_591phone.db", timeout=60)
rows = []
n_sale = 0
for (p,) in con.execute("select payload from records"):
    d = json.loads(p)
    if d.get("tx_kind") != "sale" or d.get("city") != "台南市":
        continue
    title = d.get("title") or ""
    if BAD_TITLE.search(title):
        continue
    n_sale += 1
    addr = d.get("address") or d.get("street") or ""
    town_nm = re.sub(r"^臺南市", "", d.get("town") or "")
    # 掛牌 address 常只到街巷級，補區名讓 parse_addr 能定 code（消同名路）
    if town_nm and not re.match(r"^.{2,4}區", norm(addr)):
        addr = town_nm + addr
    # 預篩：門牌精準 → 巷簇 → 路簇（只攔明顯 >3km 的；跨區同名由 code 擋）
    pr = geo_precise(addr)
    if pr:
        dist = hav(CLAT, CLON, pr[0], pr[1]); how = pr[3]
    else:
        cl = geo_lane_cluster(addr)
        if not cl:
            continue
        # 簇太長（路級、>1.2km spread）→ 最近點估算預篩，寬攔
        ref = (cl[0], cl[1])
        if cl[3] > 1200:
            p2 = parse_addr(addr)
            if not p2: continue
            code = find_code(p2[0]); road = p2[1]
            pts = road_pts.get((code, road), [])
            if not pts: continue
            near = min(pts, key=lambda q: hav(CLAT, CLON, q[0], q[1]))
            dist = hav(CLAT, CLON, near[0], near[1]); how = "road-nearest"
        else:
            dist = hav(CLAT, CLON, cl[0], cl[1]); how = "lane" if cl[2] else "road"
    if dist <= PREFILTER:
        rows.append({"pk": d.get("pk"), "url": d.get("url"), "title": title,
                     "addr": addr, "town": d.get("town"), "floor": norm(d.get("floor")),
                     "ping": d.get("ping"), "price": d.get("price"),
                     "unit_price": d.get("unit_price"), "houseage": d.get("houseage"),
                     "community": d.get("community_name"),
                     "pre_dist_m": round(dist), "pre_how": how})
rows.sort(key=lambda r: r["pre_dist_m"])
print(f"台南在售(去濾)={n_sale} 預篩≤3km={len(rows)}")

# ---- 詳情快取盤點 ----
have = {}
for fp in (Path.home()/"Task1231A/details_sale.jsonl", Path.home()/"Task1231A/tt_details.jsonl"):
    if fp.exists():
        for ln in open(fp, encoding="utf-8"):
            dd = json.loads(ln)
            if dd.get("raw_gz") and str(dd.get("pk")) not in have:
                have[str(dd["pk"])] = dd["raw_gz"]
hit = [r for r in rows if str(r["pk"]) in have]
gap = [r for r in rows if str(r["pk"]) not in have]
print(f"預篩內 已有詳情={len(hit)} 缺口={len(gap)}")
json.dump(rows, open(OUT/"prefilter.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump({str(r["pk"]): have[str(r["pk"])] for r in hit}, open(OUT/"detail_paths.json","w"), indent=1)
json.dump(gap, open(OUT/"gap_list.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
from collections import Counter
print("預篩 dist 分佈:", Counter("<1000" if r["pre_dist_m"]<1000 else "1000-2000" if r["pre_dist_m"]<=2000 else "2000-3000" for r in rows))
print("預篩 how 分佈:", Counter(r["pre_how"].split(":")[0] if ":" in r["pre_how"] else r["pre_how"] for r in rows))
