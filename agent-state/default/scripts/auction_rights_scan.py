#!/usr/bin/env python3
"""Verify 權利範圍 for every lot in auction-watch.json via ToEstate MCP analyze_foreclosure.
facts.land[].rrange / facts.building[].rrange carry the real 權利範圍 (e.g. 168分之1, 全部).
The list-level land_share field is NOT the ownership share - do not use it.
Output: ~/.hermes/data/auction_rights.jsonl (incremental) + final summary print."""
import json, os, re, subprocess, sys, time

URL = "https://toestate.tw/mcp"
DATA = os.path.expanduser("~/.hermes/data")
W = json.load(open(f"{DATA}/auction-watch.json"))
items = W["items"]
CITY = next((a for a in sys.argv[1:] if a.endswith(("市", "縣"))), None)
def in_city(x): return (not CITY) or (x.get("addr") or "").replace("臺", "台").startswith(CITY)
OUT = f"{DATA}/auction_rights.jsonl"

done = set()
if os.path.exists(OUT):
    for line in open(OUT):
        try: done.add(json.loads(line)["lot_key"])
        except Exception: pass

def parse_rrange(s):
    if not s: return None
    s = str(s).strip()
    if "全部" in s: return 1.0
    m = re.search(r"(\d+)\s*分之\s*(\d+)", s)
    if m: return int(m.group(2)) / int(m.group(1))
    m = re.search(r"(\d+)\s*/\s*(\d+)", s)
    if m: return int(m.group(1)) / int(m.group(2))
    return None

def analyze(lot_key, tries=3):
    payload = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"analyze_foreclosure","arguments":{"lot_key":lot_key,"full_text":False}}}, ensure_ascii=False)
    for t in range(tries):
        try:
            r = subprocess.run(["curl","-sS","-H","Content-Type: application/json","-H","Accept: application/json, text/event-stream","--data-binary","@-",URL],
                               input=payload.encode(), capture_output=True, timeout=90)
            for line in r.stdout.decode().splitlines():
                if line.startswith("data: "):
                    m = json.loads(line[6:])
                    if "result" in m:
                        txt = "".join(x.get("text","") for x in m["result"].get("content",[]) if x.get("type")=="text")
                        return json.loads(txt)
                    if "error" in m: return None
        except Exception:
            time.sleep(2+t*3)
    return None

todo = [x for x in items if x["lot_key"] not in done and in_city(x)]
print(f"total {len(items)}, already done {len(done)}, todo {len(todo)}", flush=True)
out = open(OUT, "a")
for i, x in enumerate(todo, 1):
    d = analyze(x["lot_key"])
    rec = {"lot_key": x["lot_key"]}
    if d:
        f = d.get("facts") or {}
        lands = f.get("land") or []
        blds = f.get("building") or f.get("buildings") or []
        if isinstance(blds, dict): blds = [blds]
        if isinstance(lands, dict): lands = [lands]
        rec["land_rrange"] = [l.get("rrange") for l in lands]
        rec["building_rrange"] = [b.get("rrange") for b in blds]
        ls = [v for v in (parse_rrange(l.get("rrange")) for l in lands) if v is not None]
        bs = [v for v in (parse_rrange(b.get("rrange")) for b in blds) if v is not None]
        rec["land_share_max"] = max(ls) if ls else None
        rec["building_share"] = min(bs) if bs else None  # building share is what you can actually own/use
        shares = (bs if bs else []) + (ls if ls else [])
        if not shares: rec["verdict"] = "unknown"
        elif all(s >= 0.999 for s in shares): rec["verdict"] = "full"
        elif max(shares) >= 0.5: rec["verdict"] = "partial_ge_half"
        else: rec["verdict"] = "partial_lt_half"
        rec["notice_has_partial"] = ("應有部分" in json.dumps(d.get("lot",{}).get("delivery",{}), ensure_ascii=False)) or ("持分" in json.dumps(d.get("lot",{}).get("delivery",{}), ensure_ascii=False))
    else:
        rec["verdict"] = "fetch_failed"
    out.write(json.dumps(rec, ensure_ascii=False) + "\n")
    out.flush()
    if i % 20 == 0: print(f"{i}/{len(todo)} done", flush=True)
    time.sleep(0.25)
print("ALL DONE", flush=True)
