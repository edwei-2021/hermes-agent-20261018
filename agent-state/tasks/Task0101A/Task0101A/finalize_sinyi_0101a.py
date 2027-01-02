#!/usr/bin/env python3
# 0101A 信義支 finalize：信義掛牌（自帶 pin）→ 同款座標校正（門牌帶/OSM路型）→ 1231A 口徑閘 → 入列
import json, math, re, sys
from pathlib import Path
sys.path.insert(0, str(Path.home() / "Task0101A"))
from prefilter_0101a import (hav, norm, parse_addr, find_code, lane_pts, road_pts,
                             CLAT, CLON, RADIUS)

TASK = Path.home() / "Task0101A"
OSM_ROADS = json.load(open(TASK/"osm_roads.json", encoding="utf-8")) if (TASK/"osm_roads.json").exists() else {}

def _pt_seg_d(p, a, b):
    k = 111320.0
    dx = (b[1]-a[1])*k*math.cos(math.radians(p[0])); dy = (b[0]-a[0])*k
    if abs(dx) < 1e-9 and abs(dy) < 1e-9:
        return hav(p[0], p[1], a[0], a[1])
    t = max(0.0, min(1.0, ((p[1]-a[1])*k*math.cos(math.radians(p[0]))*dx +
                           (p[0]-a[0])*k*dy) / (dx*dx + dy*dy)))
    px = a[1] + t*dx/(k*math.cos(math.radians(p[0]))); py = a[0] + t*dy/k
    return hav(p[0], p[1], py, px)

def osm_road_dist(road, lat, lon):
    ways = OSM_ROADS.get(road)
    if not ways:
        return None
    best = None
    for i, pts in enumerate(ways):
        lats = [q[0] for q in pts]; lons = [q[1] for q in pts]
        if not (min(lats)-0.002 <= lat <= max(lats)+0.002 and
                min(lons)-0.002 <= lon <= max(lons)+0.002):
            continue
        for a, b in zip(pts, pts[1:]):
            dd = _pt_seg_d((lat, lon), a, b)
            if best is None or dd < best[0]:
                best = (dd, i)
    return best

def fl(s):
    s = str(s or "").strip()
    m = re.match(r"^(\d+)", s)
    return int(m.group(1)) if m else None

rows, pend, rej = [], [], []
sold_off = []
# 01-02 詳情驗證層：parse_sinyi_details_0102.py 產物（404=下架；詳情價/樓層優先於列表）
parsed = {}
try:
    for ln in open(TASK/"sinyi_parsed.jsonl", encoding="utf-8"):
        p_ = json.loads(ln)
        parsed[str(p_["pk"])] = p_
except FileNotFoundError:
    pass
seen = set()
c_out = c_nofloor = c_elev = c_price = 0
for ln in open(TASK/"sinyi_list.jsonl", encoding="utf-8").read().split("\n"):
    if not ln.strip():
        continue
    r = json.loads(ln)
    hn = r.get("houseNo") or ""
    if not hn or hn in seen:
        continue
    seen.add(hn)
    pv = parsed.get(str(hn))
    if pv and pv.get("sold") is False:
        sold_off.append({"pk": str(hn), "why": "詳情404下架", "src": "信義售"})
        continue
    try:
        lat, lon = float(r["latitude"]), float(r["longitude"])
    except Exception:
        continue
    dist = hav(CLAT, CLON, lat, lon)
    if dist > 2200:
        c_out += 1
        continue
    name = norm(r.get("name") or "")
    ht = set(r.get("houselandtype") or [])
    f_lo, f_tot = fl(r.get("floor")), fl(r.get("totalfloor"))
    price = r.get("totalPrice")
    price = float(price) if price and float(price) > 0 else None
    # 01-02 詳情驗證：詳情價（元→萬）與樓層優先於列表欄
    if pv and pv.get("sold"):
        if pv.get("dp_total"):
            try: price = float(pv["dp_total"]) / 10000.0
            except (TypeError, ValueError): pass
        if pv.get("dp_floor") is not None: f_lo = fl(str(pv["dp_floor"]))
        if pv.get("dp_floors") is not None: f_tot = fl(str(pv["dp_floors"]))
    addr = norm(r.get("address") or "")
    tm = re.match(r"^([臺台]南市[^區市]{1,3}[區市])", addr)
    town = tm.group(1) if tm else ""
    tt_hit = ("D" in ht) or any(w in name for w in ("透天", "整棟", "整層"))
    if tt_hit:
        form, cap = "透天", 1100
    elif (ht & {"A", "C", "M", "L", "E"}) and f_lo is not None and f_tot is not None \
            and f_lo <= 4 and f_tot <= 5 and "電梯" not in name and "梯墅" not in name:
        form, cap = "公寓", 900
    else:
        if "電梯" in name:
            c_elev += 1
        else:
            c_nofloor += 1
        continue
    if price is None or price > cap:
        c_price += 1
        continue
    # 座標校正（同 591 A 軌容差：巷 50m／路 150m；OSM 路型 ≤30m）
    p = parse_addr(addr)
    method, acc, verify = "信義pin", None, "無校準源-待查證"
    if p:
        tw, road, lane, nong, _h = p
        code = find_code(tw)
        ref, scope = None, None
        if code:
            if lane:
                ref = lane_pts.get((code, road, lane+nong)); scope = f"{road}{lane}{nong}"
            if ref is None:
                ref = road_pts.get((code, road)); scope = road
        if ref:
            dmin = min(hav(lat, lon, q[0], q[1]) for q in ref)
            tol = 50 if lane else 150
            if dmin <= tol:
                method, acc, verify = "信義pin+門牌帶", round(dmin), "通過"
        if verify.startswith("無校準源") or (ref and acc is None):
            od = osm_road_dist(f"{road}{lane}{nong}", lat, lon) if lane else None
            if od is None:
                od = osm_road_dist(road, lat, lon)
            if od and od[0] <= 30:
                method, acc, verify = "信義pin+OSM路型", round(od[0]), "通過"
            elif ref and acc is None:
                verify = f"離{scope}門牌帶{round(dmin)}m且離OSM路型>30m-待查證"
    row = dict(pk=hn, url=r.get("shareURL") or f"https://www.sinyi.com.tw/buy/HouseIndex/{hn}",
               title=r.get("name") or "", addr=addr, town=town, form=form,
               floor=(f"{f_lo}F/{f_tot}F" if f_lo is not None else "—"),
               layout=((pv or {}).get("dp_layout") or r.get("totalLayout") or ""), floor_lo=f_lo, floor_tot=f_tot,
               price_wan=price,
               ping=(float(r["pingUsed"]) if r.get("pingUsed") else None),
               uprice_wan_ping=(round(price/float(r["pingUsed"]), 1) if r.get("pingUsed") and price else None),
               lat=lat, lon=lon, loc_method=method, loc_acc_m=acc, geo_verify=verify,
               dist_m=round(dist), est_dist_m=None,
               houseage=(lambda s: float(s) if s else None)(re.sub(r"[^\d.]", "", r.get("age") or "") or "") or None,
               community=r.get("commName") or "")
    (rows if verify == "通過" else pend).append(row)

rows.sort(key=lambda x: x["dist_m"])
pend.sort(key=lambda x: x["dist_m"])
json.dump(rows, open(TASK/"final_rows_sinyi.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(pend, open(TASK/"pending_sinyi.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(sold_off, open(TASK/"sold_off_sinyi.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"信義去重後 {len(seen)} 件｜範圍外 {c_out}｜非口徑形態 {c_nofloor}｜含電梯 {c_elev}｜金額超 {c_price}")
print(f"主軸入列 {len(rows)}（公寓 {sum(1 for r in rows if r['form']=='公寓')}／透天 {sum(1 for r in rows if r['form']=='透天')}）｜待查證 {len(pend)}")
