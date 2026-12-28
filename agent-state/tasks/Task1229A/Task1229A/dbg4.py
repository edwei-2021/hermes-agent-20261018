import json, statistics, collections
d = json.load(open("/home/kevin/Task1229A/1229A_raw.json", encoding="utf-8"))
l = d["lvr"]; s = d["sale_591"]
print("lvr:", len(l), "sale:", len(s))
hist = collections.Counter(min(r["dist_m"] // 500 * 500, 3000) for r in l)
print("lvr 距離分布(500m箱):", dict(sorted(hist.items())))
print("lvr 行政區:", collections.Counter(r["district"] for r in l).most_common())
print("lvr 最遠3筆:", [(r["addr"], r["dist_m"]) for r in sorted(l, key=lambda x: -x["dist_m"])[:3]])
print("lvr 最近3筆:", [(r["addr"], r["dist_m"]) for r in sorted(l, key=lambda x: x["dist_m"])[:3]])
print("lvr ping 中位:", statistics.median(r["ping"] for r in l), "min:", min(r["ping"] for r in l))
print("sale 行政區:", collections.Counter(r["town"] for r in s).most_common())
print("sale 最近/最遠:", s[0]["addr"], s[0]["dist_m"], "|", s[-1]["addr"], s[-1]["dist_m"])
print("ungeo 樣本:", [u["addr"] or u.get("title","")[:14] for u in d["ungeo"][:10]])
