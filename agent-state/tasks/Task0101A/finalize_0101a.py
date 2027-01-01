# 任務0101A finalize：詳情層判定 → 座標校正 → 口徑閘 → 報告
# 中心 22.998962713851007,120.21717083573968（Ed 01-01 指定）R=2000m
# 口徑沿用 1231A（Ed 12-31 定案）：
#   公寓＝本楼層≦4F 且 總樓層≦5F（詳情『樓層』欄），無電梯（標題/詳情無電梯字樣）
#   透天＝詳情型態含透天 或 整棟，總價≦800萬
#   兩類皆：總價欄以詳情為準；地址座標必經門牌庫校正（Ed 01-01 鐵則）
# 座標校正三軌：
#   A 詳情 ld+json geo → 對巷/路門牌簇 ≤150m 通過取 geo；>150m 待查證（不入主軸）
#   B 無 geo → 門牌精準(±3m)/相鄰號插值(±20m)
#   C 皆無 → 待查證清單
import gzip, json, math, re, sys, unicodedata
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path.home() / "Task0101A"))
from prefilter_0101a import (hav, norm, parse_addr, geo_precise, geo_lane_cluster,
                              find_code, lane_pts, road_pts, door_pts,
                              CLAT, CLON, RADIUS)  # 复用校正底座

TASK = Path.home() / "Task0101A"
CENT = (CLAT, CLON)

# ---- 詳情載入（新 0101A ＋ 1231A 舊快取）----
DETS = {}
for fp in [TASK/"details.jsonl", Path.home()/"Task1231A/details_sale.jsonl",
           Path.home()/"Task1231A/tt_details.jsonl", Path.home()/"Task1231A/phone_detail.jsonl"]:
    if not fp.exists():
        continue
    for ln in open(fp, encoding="utf-8"):
        try:
            r = json.loads(ln)
        except Exception:
            continue
        pk = str(r.get("pk") or "")
        if not pk:
            continue
        ts = r.get("ts_utc") or r.get("ts") or ""
        if pk not in DETS or ts >= (DETS[pk].get("ts_utc") or DETS[pk].get("ts") or ""):
            DETS[pk] = r
print(f"詳情池={len(DETS)}")

def html_of(rec):
    raw = rec.get("raw_gz") or rec.get("html") or ""
    if isinstance(raw, str) and raw.endswith(".gz") and Path(raw).exists():
        return gzip.decompress(Path(raw).read_bytes()).decode("utf-8", "replace")
    if isinstance(raw, str) and "<" in raw:
        return raw
    return ""

def ld_node(rec):
    """詳情 payload 的 ld+json 節（fetch 腳本已抽在 fields.ld_apartment）。"""
    f = rec.get("fields") or {}
    n = f.get("ld_apartment")
    return n if isinstance(n, dict) else {}

def detail_fields(rec):
    """詳情欄位：payload（fields/ld）優先，缺的從 raw HTML 補（樓層/型態標籤對）。"""
    out = dict(rec)
    n = ld_node(rec)
    node = n.get("offers") and n or (n[0] if isinstance(n, list) and n else n)
    if isinstance(node, dict):
        g = node.get("geo") or {}
        if isinstance(g, dict) and g.get("latitude"):
            out["geo_lat"] = float(g["latitude"]); out["geo_lon"] = float(g["longitude"])
        ad = node.get("address")
        if isinstance(ad, dict) and ad.get("streetAddress"):
            out["ld_street"] = ad["streetAddress"]
        elif isinstance(ad, str):
            out["ld_street"] = ad
        fl = node.get("floorSize")
        if isinstance(fl, dict) and fl.get("value"):
            out["ld_ping"] = float(fl["value"])
        offer = node.get("offers") or {}
        if isinstance(offer, dict) and offer.get("price"):
            try:
                out["ld_price_yuan"] = float(re.sub(r"[^\d.]", "", str(offer["price"])))
            except Exception:
                pass
        if node.get("numberOfRooms"):
            out["ld_rooms"] = node["numberOfRooms"]
    h = html_of(rec)
    if h:
        m = re.search(r"型態[^<]*</[^>]+>\s*(?:<[^>]+>\s*)*<[^>]*>([^<]{2,20})<", h)
        if m: out.setdefault("form_cell", m.group(1).strip())
        m = re.search(r"樓層[^<]*</[^>]+>\s*(?:<[^>]+>\s*)*<[^>]*>([^<]{2,24})<", h)
        if m: out.setdefault("floor_cell", m.group(1).strip())
    return out

# ---- 口徑判定（形態來源＝列表 floor 欄＋標題；1231A 同法）----
FLOOR_RANGE = re.compile(r"^(\d+)F(?:\s*[~～\-]\s*(\d+)F)?\s*/\s*(\d+)F", re.I)
def classify(prow, d):
    """回傳 (形態, 本楼層, 總層) 形態∈{公寓,透天,排除-電梯,其他,未知}
    列表 floor：『整棟/xF』『整層使用/xF』→透天類；『nF~mF/xF』『nF/xF』→看總層。"""
    fl = norm(prow.get("floor") or "")
    title = norm(prow.get("title") or "")
    if "電梯" in title:
        return ("排除-電梯", None, None)
    if "透天" in title or re.match(r"^(整棟|整層|整棟使用)", fl):
        return ("透天", None, None)
    m = FLOOR_RANGE.match(fl)
    if m:
        lo = int(m.group(1)); hi = int(m.group(2)) if m.group(2) else lo; tot = int(m.group(3))
        if hi - lo >= 1:
            return ("透天", lo, tot)
        if lo <= 4 and tot <= 5:
            return ("公寓", lo, tot)
        return ("其他", lo, tot)               # 總層6F+＝華廈/大樓
    if "單層" in fl:
        return ("公寓", None, None)
    if not fl:
        return ("未知", None, None)
    return ("其他", None, None)

def price_wan(rec):
    """總價（萬）：詳情 ld offers（元）優先，退列表 price（萬）。"""
    if rec.get("ld_price_yuan"):
        return round(rec["ld_price_yuan"] / 10000, 1)
    v = rec.get("price") or rec.get("price_wan")
    return float(v) if v else None

OSM_ROADS = json.load(open(TASK/"osm_roads.json", encoding="utf-8")) if (TASK/"osm_roads.json").exists() else {}

def _pt_seg_d(p, a, b):
    """p 到線段 ab 距離（m），平面近似（台南尺度夠準）。"""
    k = 111320.0
    dx = (b[1]-a[1])*k*math.cos(math.radians(p[0])); dy = (b[0]-a[0])*k
    if abs(dx) < 1e-9 and abs(dy) < 1e-9:
        return hav(p[0], p[1], a[0], a[1])
    t = max(0.0, min(1.0, ((p[1]-a[1])*k*math.cos(math.radians(p[0]))*dx +
                           (p[0]-a[0])*k*dy) / (dx*dx + dy*dy)))
    px = a[1] + t*dx/(k*math.cos(math.radians(p[0]))); py = a[0] + t*dy/k
    return hav(p[0], p[1], py, px)

def osm_road_dist(road, lat, lon, town=None):
    """geo 到 OSM 該路名幾何最近線段距離（m）。回 (dist, way_idx) or None。"""
    ways = OSM_ROADS.get(road)
    if not ways:
        return None
    best = None
    for i, pts in enumerate(ways):
        # bbox 快剪
        lats = [q[0] for q in pts]; lons = [q[1] for q in pts]
        if not (min(lats)-0.002 <= lat <= max(lats)+0.002 and
                min(lons)-0.002 <= lon <= max(lons)+0.002):
            continue
        for a, b in zip(pts, pts[1:]):
            dd = _pt_seg_d((lat, lon), a, b)
            if best is None or dd < best[0]:
                best = (dd, i)
    return best

def locate(rec):
    """座標校正三軌（Ed 01-01：座標不估算，直出座標須對實測點校正）。
    A geo 直出 → 對『同路/巷門牌帶』≤150m(巷50m) 或 OSM 同路幾何 ≤30m 通過
    B 無 geo → 門牌精準(±3m)/相鄰號插值(±20m)
    C 皆無 → 待查證"""
    p = parse_addr_addr(rec)
    if not p:
        return dict(lat=None, lon=None, method="地址不可解析", acc=None, verify="待查證")
    town, road, lane, nong, h = p
    code = find_code(town)
    ref_pts = None; scope = None
    if code:
        if lane:
            ref_pts = lane_pts.get((code, road, lane+nong)); scope = f"{road}{lane}{nong}"
        if ref_pts is None:
            ref_pts = road_pts.get((code, road)); scope = road
    if rec.get("geo_lat"):
        g = (rec["geo_lat"], rec["geo_lon"])
        dmin = (min(hav(g[0], g[1], q[0], q[1]) for q in ref_pts), scope) if ref_pts else (None, None)
        if dmin[0] is not None:
            tol = 50 if lane else 150   # 巷內巷窄容錯小；路級含門牌庫缺口容差
            if dmin[0] <= tol:
                return dict(lat=g[0], lon=g[1], method="detail-geo", acc=round(dmin[0]),
                            verify="通過", ref=f"{dmin[1]}門牌帶n={len(ref_pts)}")
        od = osm_road_dist(road, g[0], g[1], town)
        if lane:
            od_lane = osm_road_dist(f"{road}{lane}{nong}", g[0], g[1], town)
            if od_lane and od_lane[0] <= 30:
                return dict(lat=g[0], lon=g[1], method="detail-geo+OSM路型",
                            acc=round(od_lane[0]), verify="通過",
                            ref=f"OSM{road}{lane}{nong}幾何")
        if od and od[0] <= 30:
            return dict(lat=g[0], lon=g[1], method="detail-geo+OSM路型", acc=round(od[0]),
                        verify="通過", ref=f"OSM{road}幾何")
        if dmin[0] is not None:
            return dict(lat=g[0], lon=g[1], method="detail-geo", acc=round(dmin[0]),
                        verify=f"離{dmin[1]}門牌帶{round(dmin[0])}m且離OSM路型>30m-待查證")
        return dict(lat=g[0], lon=g[1], method="detail-geo", acc=None,
                    verify=f"OSM無{road}路型-無校準源")
    pr = geo_precise(rec_addr(rec))
    if pr:
        return dict(lat=pr[0], lon=pr[1], method=pr[2], acc=pr[3], verify="通過")
    return dict(lat=None, lon=None, method="定位失敗", acc=None, verify="待查證")

def rec_addr(rec):
    addr = norm(rec.get("ld_street") or rec.get("address") or rec.get("street") or "")
    if addr and not re.match(r"^[臺台]南市", addr):
        t = norm(rec.get("town") or "")
        if t: addr = t + addr
    return addr

def parse_addr_addr(rec):
    return parse_addr(rec_addr(rec))

# ---- 主流程 ----
pre = {str(r["pk"]): r for r in json.load(open(TASK/"prefilter.json", encoding="utf-8"))}
rows, pending, rejected = [], [], []
for pk, prow in pre.items():
    det = DETS.get(pk)
    if det is None:
        pending.append({"pk": pk, "url": prow["url"], "addr": prow["addr"],
                        "reason": "詳情未抓", "pre_dist_m": prow["pre_dist_m"]})
        continue
    status = str(det.get("status") or det.get("http_status") or "")
    if status in ("404", "403gone") or det.get("gone"):
        rejected.append({"pk": pk, "reason": "404下架"})
        continue
    if not (det.get("raw_gz") or det.get("html")) or (
            isinstance(det.get("raw_gz"), str) and det["raw_gz"].endswith(".gz")
            and not Path(det["raw_gz"]).exists()):
        pending.append({"pk": pk, "url": prow["url"], "addr": prow["addr"],
                        "reason": "詳情raw檔缺失", "pre_dist_m": prow["pre_dist_m"]})
        continue
    d = detail_fields(det)
    form, lo, tot = classify(prow, d)
    pw = price_wan(d)
    loc = locate(d)
    ping = d.get("ld_ping") or d.get("ping")
    up = round(pw / ping, 2) if pw and ping else None
    dist = hav(*CENT, loc["lat"], loc["lon"]) if loc["lat"] else None
    row = {"pk": pk, "url": prow["url"], "title": d.get("title") or prow.get("title"),
           "addr": d.get("ld_street") or prow["addr"], "town": d.get("town") or prow.get("town"),
           "form": form, "floor": d.get("floor_cell") or prow.get("floor"),
           "floor_lo": lo, "floor_tot": tot,
           "price_wan": pw, "ping": ping, "uprice_wan_ping": up,
           "lat": loc["lat"], "lon": loc["lon"], "loc_method": loc["method"],
           "loc_acc_m": loc["acc"], "geo_verify": loc["verify"],
           "dist_m": round(dist) if dist else None,
           "houseage": d.get("houseage") or prow.get("houseage"),
           "community": d.get("community") or prow.get("community")}
    if form == "排除-電梯":
        rejected.append({"pk": pk, "reason": "電梯", "addr": row["addr"]}); continue
    if loc["lat"] is None:
        row["why"] = "無法定位"; pending.append(row); continue
    if str(loc["verify"]).endswith("待查證") or loc["verify"] == "無校準源":
        row["why"] = loc["verify"] if loc["verify"] != "無校準源" else "geo無校準源"
        pending.append(row); continue
    if dist > RADIUS:
        rejected.append({"pk": pk, "reason": f"距離{round(dist)}m>2km", "addr": row["addr"]}); continue
    if form == "公寓" and pw is not None and pw > 1050:
        rejected.append({"pk": pk, "reason": f"公寓總價{pw:.0f}>1050萬", "addr": row["addr"]}); continue
    if form == "透天" and pw is not None and pw > 800:
        rejected.append({"pk": pk, "reason": f"透天總價{pw:.0f}>800萬", "addr": row["addr"]}); continue
    if form in ("其他",):
        rejected.append({"pk": pk, "reason": f"形態{form}(層{row['floor']})", "addr": row["addr"]}); continue
    if form == "未知":
        row["why"] = "形態待查(無樓層欄)"; pending.append(row); continue
    rows.append(row)

rows.sort(key=lambda r: r["dist_m"])
json.dump(rows, open(TASK/"final_rows.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(pending, open(TASK/"pending.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(rejected, open(TASK/"rejected.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
from collections import Counter
print(f"入列={len(rows)}（公寓={sum(1 for r in rows if r['form']=='公寓')} 透天={sum(1 for r in rows if r['form']=='透天')}）")
print(f"待查證/未抓={len(pending)} 排除={len(rejected)}")
print("排除原因:", Counter(r["reason"].split("萬")[0].split("m>")[0] if "萬" in r.get("reason","") or "m>" in r.get("reason","") else r.get("reason","") for r in rejected).most_common(8))
print("定位方法:", Counter(r["loc_method"].split(":")[0] for r in rows).most_common())
print("校正狀態:", Counter(r["geo_verify"] for r in rows).most_common(5))
