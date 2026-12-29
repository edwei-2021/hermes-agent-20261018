import zipfile, csv, io, collections, json, re, sqlite3
z = "/mnt/d/h-data/lvr-cache/season/115S3.zip"
with zipfile.ZipFile(z) as zf:
    sn = [n for n in zf.namelist() if n.startswith("s_lvr_land")]
    print("s files:", sn)
    raw = zf.read("s_lvr_land_a.csv").decode("utf-8-sig", "replace")
    rd = csv.DictReader(io.StringIO(raw))
    print("cols:", (rd.fieldnames or [])[:14])
    c = collections.Counter(); n = 0
    for row in rd:
        n += 1
        c[row.get("建物型態")] += 1
    print("rows:", n)
    print("形態 top:", c.most_common(10))
# ungeo 樣本
d = json.load(open("/home/kevin/1229A/1229A_raw.json", encoding="utf-8"))
print("ungeo sample:", [u["addr"] for u in d["ungeo"][:12]])
