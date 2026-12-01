#!/usr/bin/env python3
"""任務2 step: 附近三年內實價登錄成交（Ed 2026-10-26 新增要求）。
建物: get_comparable_transactions(address, years=3, radius 放大=距離不限, 不做相似度過濾)
      geocode 失敗 → 退 search_transactions(county,town,3年) 標 src=town
土地: get_land_section(段|小段) → 段內各地號 last_txn_date 3年內者 + 段中位數
Output: ~/.hermes/data/auction_txn.jsonl 增量。Run after auction_area_scan.py."""
import json, os, re, subprocess, sys, time
from datetime import date

URL = "https://toestate.tw/mcp"
DATA = os.path.expanduser("~/.hermes/data")
OUT = f"{DATA}/auction_txn.jsonl"
CUTOFF = (date.today().replace(year=date.today().year - 3)).isoformat()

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

AREA = {}
p = f"{DATA}/auction_area.jsonl"
if os.path.exists(p):
    for line in open(p):
        try:
            r = json.loads(line)
            if r.get("status") == "ok": AREA[r["lot_key"]] = r
        except Exception: pass

def house_recs(addr, county, town):
    t = call_tool("get_comparable_transactions",
                  {"address": addr, "county": county, "years": 3, "radius_m": 50000, "limit": 10})
    if t:
        try:
            d = json.loads(t)
            if "comparables" in d:
                out = []
                for c in d["comparables"]:
                    if c.get("date", "") >= CUTOFF:
                        out.append({"date": c.get("date"), "addr": c.get("address"),
                                    "dist_m": round(c.get("distance_m") or 0),
                                    "total": c.get("total_price"), "unit": c.get("unit_price_ping"),
                                    "ping": c.get("area_ping"), "floor": f"{c.get('floor')}/{c.get('floor_total')}",
                                    "age": c.get("age_years"), "btype": c.get("building_type"),
                                    "rooms": "/".join(str(c.get(k) or "") for k in ("rooms", "halls", "baths")).strip("/"),
                                    "park": c.get("parking_price"), "flags": c.get("remark") or "",
                                    "comm": c.get("community_name") or ""})
                return {"status": "ok", "src": "nearby", "txns": out}
        except Exception: pass
    t = call_tool("search_transactions", {"county": county, "town": town, "date_from": CUTOFF, "limit": 10})
    if t:
        try:
            items = json.loads(t).get("items") or []
            out = [{"date": i.get("transaction_date"), "addr": i.get("address_norm"), "dist_m": None,
                    "total": i.get("total_price"), "unit": i.get("unit_price_ping"),
                    "ping": i.get("area_ping"), "floor": f"{i.get('floor_num','')}/{i.get('floor_total','')}".strip("/"),
                    "age": i.get("age_years"), "btype": i.get("building_type"),
                    "rooms": "/".join(str(i.get(k) or "") for k in ("rooms", "halls", "baths")).strip("/"),
                    "park": i.get("parking_price"), "flags": i.get("remark") or "", "comm": ""}
                   for i in items if (i.get("txn_kind") or "sale") == "sale"]
            return {"status": "ok", "src": "town", "txns": out}
        except Exception: pass
    return {"status": "fetch_failed"}

def land_recs(x):
    a = re.sub(r"\s+", "", x.get("addr", ""))
    m = re.search(r"([\u4e00-\u9fff]{1,3}(?:市|縣))([\u4e00-\u9fff]{1,3}(?:區|鄉|鎮|市))([\u4e00-\u9fff]{1,8}?段)(?:([\u4e00-\u9fff]{1,6}小段))?", a)
    if m:
        county, town, sec, sub = m.group(1), m.group(2), m.group(3)[:-1], (m.group(4) or "")[:-2]
    else:  # 省轄市地址常省區名（新竹市延壽段…）→ town=縣市名（list_land_sections 同格式）
        m = re.search(r"([\u4e00-\u9fff]{1,3}(?:市|縣))([\u4e00-\u9fff]{1,8}?段)(?:([\u4e00-\u9fff]{1,6}小段))?", a)
        if not m: return {"status": "no_addr"}
        county, town, sec, sub = m.group(1), m.group(1), m.group(2)[:-1], (m.group(3) or "")[:-2]
    sk = "|".join([county, town, sec, sub])
    t = call_tool("get_land_section", {"section_key": sk})
    if not t: return {"status": "fetch_failed"}
    try:
        d = json.loads(t)
    except Exception:
        return {"status": "fetch_failed"}
    if not d.get("lands") and d.get("found") is False and not d.get("n_all"):
        return {"status": "no_data", "section": sk}
    own = {str(l.get("no")) for l in (AREA.get(x["lot_key"], {}).get("lands") or [])}
    rows = []
    for l in d.get("lands") or []:
        dte = l.get("last_txn_date") or ""
        if dte and dte >= CUTOFF:
            no = f"{l.get('land_no_main')}" + (f"-{l.get('land_no_sub')}" if l.get("land_no_sub") else "")
            rows.append({"no": no, "date": dte, "unit": l.get("last_unit_price_ping"),
                         "ping": l.get("area_ping"), "zoning": l.get("zoning_text") or "",
                         "share": l.get("last_is_share"), "own": no in own})
    rows.sort(key=lambda r: r["date"], reverse=True)
    return {"status": "ok", "src": "section", "section": sk,
            "n_3y": d.get("n_3y"), "median_3y": d.get("median_ping_3y"),
            "median_1y": d.get("median_ping_1y"), "txns": rows[:12]}

def main():
    W = json.load(open(f"{DATA}/auction-watch.json"))
    done = set()
    if os.path.exists(OUT):
        for line in open(OUT):
            try:
                r = json.loads(line)
                if r.get("status") in ("ok", "no_data"): done.add(r["lot_key"])
            except Exception: pass
    CITY = next((a for a in sys.argv[1:] if a.endswith(("市", "縣"))), None)
    def in_city(x): return (not CITY) or (x.get("addr") or "").replace("臺", "台").startswith(CITY)
    todo = [x for x in W["items"] if x["lot_key"] not in done and in_city(x)]
    print(f"total {len(W['items'])}, done {len(done)}, todo {len(todo)}", flush=True)
    f = open(OUT, "a")
    for n, x in enumerate(todo, 1):
        rec = {"lot_key": x["lot_key"]}
        if x["kind"] == "house":
            rec.update(house_recs(x.get("addr", ""), x.get("county", ""), x.get("town", "")))
        else:
            rec.update(land_recs(x))
        f.write(json.dumps(rec, ensure_ascii=False) + "\n"); f.flush()
        if n % 20 == 0: print(f"{n}/{len(todo)}", flush=True)
        time.sleep(0.4)
    f.close()
    print("ALL DONE", flush=True)

if __name__ == "__main__":
    main()
