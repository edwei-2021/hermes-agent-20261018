# 329巷全量實價（所有建物型態、所有季）
import csv, io, json, re, zipfile, unicodedata
from pathlib import Path

SEASON_DIR = "/mnt/d/h-data/lvr-cache/season"
OUT = Path.home() / "Task1229A"

def norm(s):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(s or "")))

LANE = "大同路一段329巷"
seasons = ["112S1","112S2","112S3","112S4","113S1","113S2","113S3","113S4",
           "114S1","114S2","114S3","114S4","115S1","115S2","115S3"]
rows = []
seen = set()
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
            for row in rd:
                addr = norm(row.get("土地位置建物門牌"))
                if LANE not in addr:
                    continue
                no = norm(row.get("編號"))
                key = (no, season)
                if no and key in seen:
                    continue
                seen.add(key)
                rows.append({
                    "season": season, "no": no, "addr": addr,
                    "district": row.get("鄉鎮市區"),
                    "deal": row.get("交易標的"),
                    "day": norm(row.get("交易年月日")),
                    "form": (row.get("建物型態") or "").strip(),
                    "material": row.get("主要建材"),
                    "comp_date": norm(row.get("建築完成年月")),
                    "floor": norm(row.get("移轉層次")),
                    "total_floor": norm(row.get("總樓層數")),
                    "ping": round(float(re.sub(r"[^\d.]", "", row.get("建物移轉總面積平方公尺") or "0") or 0) / 3.30579, 1),
                    "park_ping": round(float(re.sub(r"[^\d.]", "", row.get("車位移轉總面積平方公尺") or "0") or 0) / 3.30579, 1),
                    "price_wan": round(float(re.sub(r"[^\d.]", "", row.get("總價元") or "0") or 0) / 10000, 1),
                    "uprice": norm(row.get("單價元平方公尺")),
                    "elevator": row.get("電梯"),
                    "remark": norm(row.get("備註")),
                })
rows.sort(key=lambda r: (r["addr"].replace(LANE, "") or "z", -int(r["day"] or 0)))
json.dump(rows, open(OUT / "lane329_lvr.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("total:", len(rows))
import collections
print("by form:", collections.Counter(r["form"] for r in rows).most_common())
print("by season:", dict(sorted(collections.Counter(r["season"] for r in rows).items())))
