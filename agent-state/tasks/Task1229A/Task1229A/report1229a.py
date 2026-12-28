import csv, json, statistics
from pathlib import Path

OUT = Path.home() / "Task1229A"
d = json.load(open(OUT / "1229A_raw.json", encoding="utf-8"))
sale, lvr = d["sale_591"], d["lvr"]

with open(OUT / "1229A_sale_591.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["掛牌代碼591", "距離m", "行政區", "地址", "標題", "樓層", "坪數", "總價萬",
                "建單萬每坪", "屋齡", "社區", "定位方式", "URL"])
    for r in sale:
        w.writerow([r["pk"], r["dist_m"], (r.get("town") or "").replace("台南市", ""),
                    r["addr"], r["title"], r["floor"], r["ping"], r["price"],
                    r.get("unit_price"), r.get("houseage"), r.get("community") or "",
                    r["geo_by"], r["url"]])

with open(OUT / "1229A_lvr_3yr.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["內政部案號", "距離m", "行政區", "地址", "交易日", "登記坪(扣車位)", "總價萬",
                "單價萬每坪", "移轉層次", "總樓層", "季"])
    for r in sorted(lvr, key=lambda x: x["dist_m"]):
        w.writerow([r["no"], r["dist_m"], r["district"], r["addr"], r["day"], r["ping"],
                    r["price_wan"], r.get("uprice_wan_ping"), r["floor"],
                    r["total_floor"], r["season"]])

def band(rs):
    b = {"≤1km": 0, "1–2km": 0, "2–3km": 0}
    for r in rs:
        m = r["dist_m"]
        b["≤1km" if m <= 1000 else "1–2km" if m <= 2000 else "2–3km"] += 1
    return b

sp = [r["price"] for r in sale if r.get("price")]
su = [r["unit_price"] for r in sale if r.get("unit_price")]
lp = [r["price_wan"] for r in lvr if r.get("price_wan")]
lu = [r["uprice_wan_ping"] for r in lvr if r.get("uprice_wan_ping")]
print("SALE bands:", band(sale), "n=", len(sale))
print("  總價中位:", round(statistics.median(sp), 0), "萬  單價中位:", round(statistics.median(su), 2), "萬/坪")
print("LVR bands:", band(lvr), "n=", len(lvr))
print("  總價中位:", round(statistics.median(lp), 0), "萬  單價中位:", round(statistics.median(lu), 2), "萬/坪")
# 25-29年 vs 113-115 價格帶
import collections
by_year = collections.defaultdict(list)
for r in lvr:
    by_year[r["day"][:3]].append(r["uprice_wan_ping"])
for k in sorted(by_year):
    v = [x for x in by_year[k] if x]
    print(f"  {k}年 單價中位 {round(statistics.median(v),2)} (n={len(v)})")
print("\n最近平案 top12:")
for r in sale[:12]:
    print(f"  {r['dist_m']}m {r['pk']} {r['addr']} {r['floor']} {r['ping']}坪 {r['price']}萬 {r['title'][:20]}")
print("\n巷內/200m内 實價:")
for r in sorted(lvr, key=lambda x: x["dist_m"])[:8]:
    print(f"  {r['dist_m']}m {r['day']} {r['addr']} {r['ping']}坪 {r['price_wan']}萬 層{r['floor']}/{r['total_floor']}")
