# 1231A 增補：透天≦800萬（Ed 12-31 指定）——快照池候選＋實價「透天厝」對照
# 口徑：同一中心（勝利路206巷83號）3km；總價≦800萬；本楼層代理＝整棟/標題含透天；
#       行政區白名單（防同名路段劫持：12-31 教訓 佳里/玉井/中埔同路名假陽性）；
#       型態最終確認＝詳情頁（fetch_tt_details.py）。
import csv, io, json, re, zipfile
from pathlib import Path
from collections import Counter
import tngeo_1231 as G

TASK = Path.home() / "Task1231A"
POOLS = "/mnt/d/h-data/datacore/pools"
SEASON_DIR = "/mnt/d/h-data/lvr-cache/season"
import sqlite3

TOWNS = {"台南市東區", "台南市中西區", "台南市北區", "台南市南區", "台南市永康區"}
TOWNS_LVR = {"東區", "中西區", "北區", "南區", "永康區"}
WHOLE = re.compile(r"^1F(~\d+F)?/(\d+)F$")

con = sqlite3.connect(f"file:{POOLS}/t03_591phone.db?busy_timeout=8000", uri=True)
cand, miss_geo = [], []
for key, payload, gone in con.execute("select key,payload,gone_at from records"):
    p = json.loads(payload)
    if p.get("tx_kind") != "sale" or p.get("city") != "台南市" or gone:
        continue
    if p.get("town") not in TOWNS:
        continue
    pr = p.get("price") or 1e9
    if pr > 800:
        continue
    fl = str(p.get("floor") or "")
    ti = str(p.get("title") or "")
    is_tt = "透天" in ti or "透天" in str(p.get("community_name") or "")
    is_whole = bool(WHOLE.match(fl)) or "整棟" in ti or "整棟" in ti
    if not (is_tt or is_whole):
        continue
    addr = (p.get("address") or p.get("street") or "")
    row = {"pk": p["pk"], "price": pr, "ping": p.get("ping"), "town": p["town"],
           "addr": addr, "floor": fl, "title": ti, "url": p.get("url"),
           "tt_title": is_tt, "dist_m": None, "geo_by": None}
    g = G.geocode(addr)
    if g:
        lat, lon, how = g
        d = G.hav(lat, lon, G.CLAT, G.CLON)
        row["dist_m"], row["geo_by"] = round(d), how
        if d <= 3000:
            cand.append(row)
    else:
        miss_geo.append(row)  # 快照定位失敗→詳情抓完整地址後重定位
print(f"候選(白名單+3km)={len(cand)}  待詳情重定位={len(miss_geo)}")
print(Counter(c["town"] for c in cand))

# ---- 實價：透天厝 近3年 3km 內（task1231a B 節同源鏈，建物型態改透天厝＋區白名單）----
def norm(s):
    import unicodedata
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(s or "")))

CUTOFF = "1130101"
seen, lvr = set(), []
for season in ["113S1", "113S2", "113S3", "113S4", "114S1", "114S2", "114S3", "114S4",
               "115S1", "115S2", "115S3"]:
    zp = f"{SEASON_DIR}/{season}.zip"
    if not Path(zp).exists():
        print("MISSING", season)
        continue
    with zipfile.ZipFile(zp) as zf:
        for n in zf.namelist():
            if not (n.startswith("d_lvr_land_") and n.endswith(".csv")
                    and not re.search(r"_(build|land|park|time)\.csv$", n)):
                continue
            raw = zf.read(n).decode("utf-8-sig", "replace")
            rd = csv.DictReader(io.StringIO(raw))
            if "編號" not in (rd.fieldnames or []):
                continue
            for r in rd:
                if (r.get("建物型態") or "").strip() != "透天厝":
                    continue
                if norm(r.get("鄉鎮市區")) not in TOWNS_LVR:
                    continue
                day = norm(r.get("交易年月日"))
                if not day or day < CUTOFF:
                    continue
                area = float(re.sub(r"[^\d.]", "", r.get("建物移轉總面積平方公尺") or "0") or 0)
                park = float(re.sub(r"[^\d.]", "", r.get("車位移轉總面積平方公尺") or "0") or 0)
                area_net = area - park
                if "車位" in (r.get("交易標的") or "") and "建物" not in (r.get("交易標的") or ""):
                    continue
                no = norm(r.get("編號"))
                if not no or no in seen:
                    continue
                seen.add(no)
                addr = norm(r.get("土地位置建物門牌"))
                g = G.geocode(addr)
                if not g:
                    continue
                lat, lon, meth = g
                dist = G.hav(G.CLAT, G.CLON, lat, lon)
                if dist <= 3000:
                    price = float(re.sub(r"[^\d.]", "", r.get("總價元") or "0") or 0)
                    bping = area_net / 3.30579
                    lvr.append({"no": no, "season": season, "addr": addr,
                                "district": r.get("鄉鎮市區"), "day": day,
                                "ping": round(bping, 1),
                                "price_wan": round(price / 10000, 1) if price else None,
                                "uprice_wan_ping": round(price / 10000 / bping, 2) if price and bping else None,
                                "floor": norm(r.get("移轉層次")),
                                "total_floor": norm(r.get("總樓層數")),
                                "dist_m": round(dist)})
lvr.sort(key=lambda x: -int(x["day"]))
print(f"實價透天厝(近3年)3km內={len(lvr)}")

json.dump({"center": {"addr": "台南市勝利路206巷83號", "lat": G.CLAT, "lon": G.CLON},
           "tt_candidates": cand, "tt_pending_geo": miss_geo, "tt_lvr": lvr},
          open(TASK / "1231A_tt_raw.json", "w", encoding="utf-8"), ensure_ascii=False)
print("WROTE 1231A_tt_raw.json")
