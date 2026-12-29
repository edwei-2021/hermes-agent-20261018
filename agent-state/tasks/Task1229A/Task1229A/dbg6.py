import json, collections, sqlite3
d = json.load(open("/home/kevin/Task1229A/1229A_raw.json", encoding="utf-8"))
# ungeo 只有 addr——回池查 town
con = sqlite3.connect("/mnt/d/h-data/datacore/pools/t03_591phone.db", timeout=60)
towns = {}
for (p,) in con.execute("select payload from records where json_extract(payload,'$.city')='台南市' and json_extract(payload,'$.tx_kind')='sale'"):
    x = json.loads(p)
    towns[str(x.get("pk"))] = (x.get("town"), x.get("address"), x.get("title"))
c = collections.Counter()
urban = []
for u in d["ungeo"]:
    t = towns.get(str(u["pk"]), (None,))[0] or "?"
    c[t] += 1
    if t in ("台南市東區", "台南市南區", "台南市中西區", "台南市北區"):
        urban.append((t, u["addr"], (u.get("title") or "")[:22]))
print("ungeo by town:", c.most_common())
print("\n市區內 ungeo 明細:")
for t in urban:
    print(t)
