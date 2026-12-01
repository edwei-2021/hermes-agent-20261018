#!/usr/bin/env python3
"""任務2 step: land 面積 via analyze_foreclosure facts.land (per-landno area_m2/share_m2).
清單 API 無 main_area_ping for land → 由此補。Output: ~/.hermes/data/auction_area.jsonl
Incremental: status ok 跳過；fetch_failed 重試。Run before auction_report_gen.py."""
import json, os, subprocess, sys, time

URL = "https://toestate.tw/mcp"
DATA = os.path.expanduser("~/.hermes/data")
OUT = f"{DATA}/auction_area.jsonl"

def call_tool(name, arguments, tries=3):
    payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                          "params": {"name": name, "arguments": arguments}}, ensure_ascii=False)
    for t in range(tries):
        try:
            r = subprocess.run(["curl", "-sS", "-H", "Content-Type: application/json",
                                "-H", "Accept: application/json, text/event-stream",
                                "--data-binary", "@-", URL],
                               input=payload.encode(), capture_output=True, timeout=90)
            for line in r.stdout.decode().splitlines():
                if line.startswith("data: "):
                    m = json.loads(line[6:])
                    if "result" in m:
                        return "".join(c.get("text", "") for c in m["result"].get("content", []) if c.get("type") == "text")
        except Exception:
            time.sleep(3 + t * 5)
    return None

W = json.load(open(f"{DATA}/auction-watch.json"))
done = set()
if os.path.exists(OUT):
    for line in open(OUT):
        try:
            r = json.loads(line)
            if r.get("status") == "ok": done.add(r["lot_key"])
        except Exception: pass
CITY = next((a for a in sys.argv[1:] if a.endswith(("市", "縣"))), None)
def in_city(x): return (not CITY) or (x.get("addr") or "").replace("臺", "台").startswith(CITY)
todo = [x for x in W["items"] if x["kind"] == "land" and x["lot_key"] not in done and in_city(x)]
print(f"land total {sum(1 for x in W['items'] if x['kind']=='land')}, done {len(done)}, todo {len(todo)}", flush=True)
f = open(OUT, "a")
for n, x in enumerate(todo, 1):
    t = call_tool("analyze_foreclosure", {"lot_key": x["lot_key"]})
    rec = {"lot_key": x["lot_key"], "status": "fetch_failed"}
    if t:
        try:
            lands = (json.loads(t).get("facts") or {}).get("land") or []
            rec = {"lot_key": x["lot_key"], "status": "ok",
                   "land_m2": round(sum(l.get("area_m2") or 0 for l in lands), 1),
                   "share_m2": round(sum(l.get("share_m2") or l.get("area_m2") or 0 for l in lands), 1),
                   "lands": [{"no": str(l.get("landno")), "m2": l.get("area_m2"),
                              "sm2": l.get("share_m2")} for l in lands]}
        except Exception:
            pass
    f.write(json.dumps(rec, ensure_ascii=False) + "\n"); f.flush()
    if n % 20 == 0: print(f"{n}/{len(todo)}", flush=True)
    time.sleep(0.4)
f.close()
print("ALL DONE", flush=True)
