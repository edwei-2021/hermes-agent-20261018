import json, collections
d = json.load(open("/home/kevin/Task1229A/1229A_raw.json", encoding="utf-8"))
c = collections.Counter((u["addr"] or "«null»") for u in d["ungeo"])
print("distinct:", len(c))
for a, n in c.most_common(60):
    print(n, a)
