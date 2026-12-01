#!/usr/bin/env python3
"""Fetch market estimates (analyze_foreclosure market.estimate) for 持分≥1/6 但 <1/3 lots,
to judge Ed's 「特別低的價格」 exception. Incremental: ~/.hermes/data/auction_market_g6.json.
Rule applied downstream (report gen): keep ge_sixth only if 等價全價(底價÷持分) <= 0.6 x reference_total,
or (no estimate) floor price <= 200萬, flagged 無市價估算."""
import json, os, re, subprocess, sys, time
URL = "https://toestate.tw/mcp"
DATA = os.path.expanduser("~/.hermes/data")
W = json.load(open(f"{DATA}/auction-watch.json"))
recs = {}
if os.path.exists(f"{DATA}/auction_rights.jsonl"):
    for line in open(f"{DATA}/auction_rights.jsonl"):
        try:
            r = json.loads(line); recs[r["lot_key"]] = r
        except Exception: pass
def parse_rrange(s):
    if not s: return None
    s = str(s).strip()
    if "全部" in s: return 1.0
    m = re.search(r"(\d+)\s*分之\s*(\d+)", s)
    if m: return int(m.group(2))/int(m.group(1))
    m = re.search(r"(\d+)\s*/\s*(\d+)", s)
    if m: return int(m.group(1))/int(m.group(2))
    return None
def share_of(r):
    sh = [v for v in (parse_rrange(s) for s in (r.get("building_rrange") or []) + (r.get("land_rrange") or [])) if v is not None]
    return min(sh) if sh else None
CITY = next((a for a in sys.argv[1:] if a.endswith(("市", "縣"))), None)
g6 = [x for x in W["items"] if (not CITY or (x.get("addr") or "").replace("臺", "台").startswith(CITY)) and (lambda s: s is not None and 1/6 - 1e-9 <= s < 1/3 - 1e-9)(share_of(recs.get(x["lot_key"]) or {}))]
mf = f"{DATA}/auction_market_g6.json"
out = json.load(open(mf)) if os.path.exists(mf) else {}
def analyze(lot_key):
    payload = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"analyze_foreclosure","arguments":{"lot_key":lot_key,"full_text":False}}}, ensure_ascii=False)
    for t in range(3):
        try:
            r = subprocess.run(["curl","-sS","-H","Content-Type: application/json","-H","Accept: application/json, text/event-stream","--data-binary","@-",URL], input=payload.encode(), capture_output=True, timeout=90)
            for line in r.stdout.decode().splitlines():
                if line.startswith("data: "):
                    m = json.loads(line[6:])
                    if "result" in m:
                        txt = "".join(x.get("text","") for x in m["result"].get("content",[]) if x.get("type")=="text")
                        return json.loads(txt)
        except Exception: time.sleep(2+t*3)
    return None
todo = [x for x in g6 if x["lot_key"] not in out]
print(f"g6 {len(g6)}, todo {len(todo)}", flush=True)
for i,x in enumerate(todo,1):
    d = analyze(x["lot_key"])
    mk = (d or {}).get("market") or {}
    est = mk.get("estimate") or {}
    out[x["lot_key"]] = {"ref_total": est.get("reference_total"), "conf": est.get("confidence"), "n_comp": len(mk.get("comparables") or [])}
    json.dump(out, open(mf,"w"), ensure_ascii=False)
    time.sleep(0.2)
print("ALL DONE", len(out), flush=True)
