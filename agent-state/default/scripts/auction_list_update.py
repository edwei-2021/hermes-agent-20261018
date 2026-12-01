#!/usr/bin/env python3
"""任務2 step 1: refresh auction-watch.json from ToEstate MCP get_foreclosures.
Counties: 台北市/新竹市/新竹縣/台南市/高雄市 × house/land, 第2拍起, 底價≤3000萬.
Merge by lot_key: update price/round/date/delivery/reason; new lots get first_seen;
lots no longer listed (標售中→拍定/撤銷) are removed. Prints NEW/PRICE-CHANGED/GONE summary.
NOTE: list-level land_share/is_full are NOT reliable rights fields (see skill)."""
import json, os, subprocess, sys, time
from datetime import date

URL = "https://toestate.tw/mcp"
DATA = os.path.expanduser("~/.hermes/data")
RAW = f"{DATA}/auction_raw"
DAY = date.today().isoformat()
COUNTIES = {"台北市": "台北", "新竹市": "新竹", "新竹縣": "新竹", "台南市": "台南", "高雄市": "高雄"}

def fetch(county, kind, tries=3):
    args = {"county": county, "status": "selling", "kind": kind, "rounds": "2,3,4,5+,應買",
            "max_price": 30000000, "hide_suspect": False, "sort": "price", "limit": 200}
    payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                          "params": {"name": "get_foreclosures", "arguments": args}}, ensure_ascii=False)
    for t in range(tries):
        try:
            r = subprocess.run(["curl", "-sS", "-H", "Content-Type: application/json",
                                "-H", "Accept: application/json, text/event-stream",
                                "--data-binary", "@-", URL],
                               input=payload.encode(), capture_output=True, timeout=120)
            for line in r.stdout.decode().splitlines():
                if line.startswith("data: "):
                    m = json.loads(line[6:])
                    if "result" in m:
                        txt = "".join(c.get("text", "") for c in m["result"].get("content", []) if c.get("type") == "text")
                        return json.loads(txt)
        except Exception:
            time.sleep(3 + t * 5)
    return None

def norm(it, region, kind):
    area = it.get("main_area_ping")
    fp = it.get("floor_price") or 0
    dv = it.get("delivery") or {}
    return {
        "region": region, "kind": kind, "town": it.get("town", ""),
        "addr": it.get("address_raw", ""), "round": it.get("sale_round", ""),
        "date": it.get("sale_date", ""), "floor_price": fp,
        "area_ping": round(area, 1) if area else None,
        "unit_ping": round(fp / area) if (area and fp) else None,
        "delivery": dv.get("label", ""), "reason": dv.get("summary", ""),
        "share": it.get("land_share"), "is_full": it.get("is_full"),
        "court": it.get("court", ""), "lot_key": it["lot_key"],
        "n_houses": it.get("n_houses"), "n_lands": it.get("n_lands"),
    }

W = json.load(open(f"{DATA}/auction-watch.json"))
old = {x["lot_key"]: x for x in W["items"]}
CITIES = [a for a in sys.argv[1:] if a in COUNTIES]
def targeted(o): return (not CITIES) or any((o.get("addr") or "").replace("臺", "台").startswith(c) for c in CITIES)
fresh, warn = None, None
new_items, new_keys, changed = [], [], []
for county, region in COUNTIES.items():
    if CITIES and county not in CITIES: continue
    for kind in ("house", "land"):
        d = fetch(county, kind)
        if not d or not d.get("items"):
            print(f"WARN empty/failed {county} {kind}", flush=True)
            continue
        os.makedirs(RAW, exist_ok=True)
        open(f"{RAW}/{county}_{kind}.json", "w").write(json.dumps(d, ensure_ascii=False))
        fresh = d.get("freshness") or fresh
        warn = d.get("data_warning") or warn
        for it in d["items"]:
            x = norm(it, region, kind)
            k = x["lot_key"]
            if k in old:
                o = old[k]
                if o.get("floor_price") != x["floor_price"] or o.get("round") != x["round"]:
                    changed.append((k, o.get("round"), o.get("floor_price"), x["round"], x["floor_price"]))
                x["first_seen"] = o.get("first_seen", "2026-10-25")
                for rk in ("rights2", "rights2_share", "rights2_rrange"):
                    if rk in o: x[rk] = o[rk]
            else:
                x["first_seen"] = DAY
                new_keys.append((region, kind, x["addr"], x["round"], x["floor_price"]))
            new_items.append(x)
        time.sleep(0.5)

fetched = {x["lot_key"] for x in new_items}
gone = [k for k, o in old.items() if targeted(o) and k not in fetched]
keep_old = [o for k, o in old.items() if k not in fetched and not targeted(o)]
W["items"] = new_items + keep_old
W["total_lots"] = len(W["items"])
W["updated"] = DAY
if warn: W["data_warning"] = warn
json.dump(W, open(f"{DATA}/auction-watch.json", "w"), ensure_ascii=False, indent=1)
print(f"TOTAL {len(W['items'])} | NEW {len(new_keys)} | PRICE/ROUND-CHANGED {len(changed)} | GONE {len(gone)}")
for r in new_keys: print("NEW:", r[0], r[1], r[2][:30], r[3], f"{r[4]/1e4:.1f}萬")
for c in changed[:20]: print("CHG:", c[0][:40], f"{c[1]} {c[2]/1e4:.1f}萬 -> {c[3]} {c[4]/1e4:.1f}萬")
print("ALL DONE")
