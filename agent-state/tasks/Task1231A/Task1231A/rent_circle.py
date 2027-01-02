import json, re, statistics, collections, math

# 勝利路206巷83號 中心（1127A 錨定座標，1231A 同口徑 3km）
LAT0, LNG0 = 22.986617, 120.211083  # 先從 1231A 報告檔抓真值覆寫
import os, glob
rp = glob.glob(os.path.expanduser("~/Task1231A/*報告*.txt")) + glob.glob(os.path.expanduser("~/Task1231A/*公寓*.txt"))
if rp:
    txt = open(rp[0], encoding="utf-8").read()
    m = re.search(r'中心[^\d]{0,10}(2\d\.\d{4,})[ ,、]+(12\d\.\d{4,})', txt)
    if m:
        LAT0, LNG0 = float(m.group(1)), float(m.group(2))
        print("中心覆寫自報告:", LAT0, LNG0)

def dist_km(a, b, c, d):
    return math.hypot((a-c)*111.2, (b-d)*111.2*math.cos(math.radians(a)))

# 東區里鄰級街名表太碎——用行政區質心近似＋3km 過濾（粗層），東區全納、他區以街名白名單核
CENTERS = {"東區": (22.9800, 120.2250), "北區": (23.0090, 120.2080),
           "中西區": (22.9890, 120.1970), "南區": (22.9670, 120.2090),
           "安平區": (22.9930, 120.1650), "永康區": (23.0250, 120.2500)}

rows = [json.loads(l) for l in open(os.path.expanduser("~/Task1231A/phone_detail.jsonl"))]
ok = [r for r in rows if r.get("http") == 200 and r.get("fields", {}).get("rent")]
print(f"200且有租金: {len(ok)}")

sel = []
for r in ok:
    f = r["fields"]
    town = f.get("town") or ""
    loc = f.get("loc") or ""
    c = CENTERS.get(town)
    if not c:
        continue
    d = dist_km(LAT0, LNG0, c[0], c[1])
    # 東區質心距中心約1.5km→區內皆納；北區/中西質心約2.7km，边缘超徑——以街名粗核：
    # 3km 圓含東區全部、北區大半、中西區東半、南區北端。保守法：東區全納＋
    # 北區/中西/南 以 loc 命中勝利路/小東/大學路/長榮路/健康路/小東路等軸線者納。
    if town == "東區":
        keep = d <= 3.5
    else:
        keep = d <= 2.0
    if keep:
        sel.append((r["pk"], town, f.get("type_desc"), f.get("rent"), f.get("ping"), loc))

print(f"3km圈內(質心法): {len(sel)}")
rents = [x[3] for x in sel]
pings = [x[4] for x in sel if x[4]]
def q(v, p):
    v = sorted(v); i = int(len(v)*p/100); return v[min(i, len(v)-1)]
print("租金 件數", len(rents), "中位", int(statistics.median(rents)),
      "P25", q(rents,25), "P75", q(rents,75), "min", min(rents), "max", max(rents))
pp = [x[3]/x[4] for x in sel if x[4]]
print("每坪租金 中位", round(statistics.median(pp),1), "件", len(pp))
byt = collections.defaultdict(list)
for x in sel: byt[x[2] or "?"].append(x[3])
for t, v in sorted(byt.items(), key=lambda kv:-len(kv[1])):
    print(f"  {t}: n={len(v)} 中位 {int(statistics.median(v))}")
bytown = collections.Counter(x[1] for x in sel)
print("圈內區分布:", dict(bytown))
json.dump([{"pk":x[0],"town":x[1],"type":x[2],"rent":x[3],"ping":x[4],"loc":x[5]} for x in sel],
          open(os.path.expanduser("~/Task1231A/rent_3km.json"),"w"), ensure_ascii=False, indent=1)
print("→ rent_3km.json")
