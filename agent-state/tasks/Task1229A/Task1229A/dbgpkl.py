import pickle, sys
sys.path.insert(0, "/home/kevin")
for f in ("lvr_tn.pkl", "lvr_rent_tn.pkl"):
    p = f"/mnt/d/h-data/lvr-cache/{f}"
    try:
        obj = pickle.load(open(p, "rb"))
    except Exception as e:
        print(f, "LOAD FAIL", type(e).__name__, e); continue
    print(f, type(obj).__name__, len(obj))
    if isinstance(obj, dict):
        ks = list(obj.items())[:2]
        print(" sample:", ks)
    else:
        print(" sample:", obj[:2])
        import collections
        days = []
        for r in obj:
            d = str(r.get("交易年月日") or r.get("day") or "") if isinstance(r, dict) else ""
            if d: days.append(d)
        if days:
            print(" day range:", min(days), "~", max(days), "n=", len(days))
            hits = [r for r in obj if isinstance(r, dict) and "329巷" in "".join(str(v) for v in r.values()) and "大同路一段" in "".join(str(v) for v in r.values())]
            print(" 329巷 hits:", len(hits))
            for h in hits[:12]:
                print("  ", {k: h[k] for k in list(h)[:12]})
