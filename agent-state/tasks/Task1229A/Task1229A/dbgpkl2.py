# 核對：pool(pkl) 掃到 17 vs 原始CSV 6 的差異
import pickle, re, unicodedata, collections
def norm(s):
    return re.sub(r"\s+","",unicodedata.normalize("NFKC",str(s or "")))
d = pickle.load(open("/mnt/d/h-data/pools/lvr-cache/lvr_tn.pkl","rb"))
print("type:", type(d), "len:", len(d))
# 猜結構：tuple(2)，找 dict-list
def scan(obj, tag):
    if isinstance(obj, list) and obj and isinstance(obj[0], dict):
        hits = [r for r in obj if "329巷" in norm(r.get("土地位置建物門牌","")) and "大同路一段" in norm(r.get("土地位置建物門牌",""))]
        print(tag, "rows:", len(obj), "hits:", len(hits))
        c = collections.Counter()
        for r in hits:
            a = norm(r.get("土地位置建物門牌"))
            c[(a, r.get("_q") or r.get("交易年月日"), r.get("編號"))] += 1
        for k in sorted(c): print("  ", k)
    else:
        print(tag, type(obj), len(obj) if hasattr(obj,"__len__") else "")
for i, part in enumerate(d):
    scan(part, f"part{i}")
