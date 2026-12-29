import csv, re, unicodedata
def norm(s):
    if not s: return ""
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(s)))
hits = {}
with open("/mnt/d/h-data/geo/tn_doorplate.csv", encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        r = norm(row["街路段"])
        if r in ("鹽埕路", "府前路", "府前路一段", "府前路二段", "大智街", "大智一街"):
            hits[r] = hits.get(r, 0) + 1
print("門牌池街段存在:", hits)
