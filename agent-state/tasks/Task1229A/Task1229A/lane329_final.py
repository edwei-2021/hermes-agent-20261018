# 1229A 最終版：大同路一段329巷 全量實價（原始 season zip，15季全扫，不預篩）
import csv, io, json, re, zipfile, unicodedata, collections
from pathlib import Path

SEASON_DIR = "/mnt/d/h-data/lvr-cache/season"
OUT = Path.home() / "Task1229A"

def norm(s):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(s or "")))

seasons = ["112S1","112S2","112S3","112S4","113S1","113S2","113S3","113S4",
           "114S1","114S2","114S3","114S4","115S1","115S2","115S3"]
rows, seen = [], set()
for season in seasons:
    zp = f"{SEASON_DIR}/{season}.zip"
    if not Path(zp).exists():
        print("MISSING", season); continue
    with zipfile.ZipFile(zp) as zf:
        names = [n for n in zf.namelist() if n.startswith("d_lvr_land_") and n.endswith(".csv")
                 and not re.search(r"_(build|land|park|time)\.csv$", n)]
        for n in names:
            raw = zf.read(n).decode("utf-8-sig", "replace")
            for row in csv.DictReader(io.StringIO(raw)):
                addr = norm(row.get("土地位置建物門牌"))
                if not addr.startswith("臺南市") or "大同路一段" not in addr:
                    continue
                no = norm(row.get("編號"))
                key = (no, season)
                if no and key in seen:
                    continue
                seen.add(key)
                rows.append({
                    "season": season, "no": no, "addr": addr,
                    "in329lane": "329巷" in addr,
                    "deal": (row.get("交易標的") or "").strip(),
                    "day": norm(row.get("交易年月日")),
                    "form": (row.get("建物型態") or "").strip(),
                    "material": (row.get("主要建材") or "").strip(),
                    "comp_date": norm(row.get("建築完成年月")),
                    "floor": norm(row.get("移轉層次")),
                    "total_floor": norm(row.get("總樓層數")),
                    "ping": round(float(re.sub(r"[^\d.]", "", row.get("建物移轉總面積平方公尺") or "0") or 0)/3.30579, 1),
                    "price_wan": round(float(re.sub(r"[^\d.]", "", row.get("總價元") or "0") or 0)/10000, 1),
                    "uprice": norm(row.get("單價元平方公尺")),
                    "elevator": (row.get("電梯") or "").strip(),
                    "remark": norm(row.get("備註")),
                })
rows.sort(key=lambda r: (not r["in329lane"], r["addr"], -int(r["day"] or 0)))
json.dump(rows, open(OUT/"lane329_final.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
lane = [r for r in rows if r["in329lane"]]
print("total 大同路一段:", len(rows), "| 329巷內:", len(lane))
print("巷內 by deal:", collections.Counter(r["deal"] for r in lane).most_common())
print("巷內 by form:", collections.Counter(r["form"] for r in lane).most_common())
for r in lane:
    print(f"{r['addr']} | {r['deal']} | {r['form']} | {r['day']} | {r['floor']}/{r['total_floor']} | "
          f"{r['ping']}坪 | {r['price_wan']}萬 | {r['uprice']}元/平方公尺 | {r['no']}")
print("\n== 主路其餘（非329巷）前20 ==")
for r in rows[:20]:
    if not r["in329lane"]:
        print(f"{r['addr']} | {r['deal']} | {r['form']} | {r['day']} | {r['price_wan']}萬 | {r['no']}")
