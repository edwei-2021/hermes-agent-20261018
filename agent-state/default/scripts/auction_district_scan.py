#!/usr/bin/env python3
"""補齊法拍標的行政區（town 欄空白/全形空白者）→ ~/.hermes/data/auction_district.json
土地：search_lands(county, section) 取該段 town；建物：search_transactions(county, address=路段) 從成交地址抽行政區。
增量：已在 auction_district.json 的 lot_key 跳過。"""
import json, os, re, subprocess, sys
DATA = os.path.expanduser("~/.hermes/data")
URL = "https://toestate.tw/mcp"
def call_tool(name, arguments, tries=3):
    payload = json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":name,"arguments":arguments}}, ensure_ascii=False)
    for i in range(tries):
        try:
            r = subprocess.run(["curl","-sS","-H","Content-Type: application/json","-H","Accept: application/json, text/event-stream","--data-binary","@-",URL],
                               input=payload.encode(), capture_output=True, timeout=90)
            for line in r.stdout.decode().splitlines():
                if line.startswith("data: "):
                    m = json.loads(line[6:])
                    if "result" in m:
                        return "".join(c.get("text","") for c in m["result"].get("content",[]) if c.get("type")=="text")
                    if "error" in m: return None
        except Exception:
            pass
    return None
def norm(s): return (s or "").replace("臺","台")
def dist_from_addr(a):
    m = re.search(r"[\u4e00-\u9fff]{1,3}(?:市|縣)([\u4e00-\u9fff]{1,2}(?:區|鄉|鎮))", norm(a))
    return m.group(1) if m else None
def county_of(a):
    m = re.search(r"([\u4e00-\u9fff]{1,3}(?:市|縣))", norm(a))
    return m.group(1) if m else None
def main():
    W = json.load(open(f"{DATA}/auction-watch.json"))
    path = f"{DATA}/auction_district.json"
    DIST = json.load(open(path)) if os.path.exists(path) else {}
    CITY = next((a for a in sys.argv[1:] if a.endswith(("市", "縣"))), None)
    todo = []
    for x in W["items"]:
        if CITY and not (x.get("addr") or "").replace("臺", "台").startswith(CITY):
            continue
        if DIST.get(x["lot_key"]): continue
        a = re.sub(r"\s+","", x.get("addr",""))
        if dist_from_addr(a) or (x.get("town") or "").strip(): continue
        todo.append(x)
    print("todo", len(todo))
    n = 0
    for x in todo:
        a = re.sub(r"\s+","", x.get("addr",""))
        county = county_of(a)
        town = None
        if x["kind"] == "land":
            m = re.search(r"(?:市|縣)(?:[\u4e00-\u9fff]{1,3}(?:區|鄉|鎮))?([\u4e00-\u9fff]{1,8}?段)", a)
            if m and county:
                t = call_tool("search_lands", {"county": county, "section": m.group(1), "limit": 5})
                if t:
                    try:
                        for it in json.loads(t).get("items", []):
                            if it.get("town"): town = it["town"]; break
                    except Exception: pass
        else:
            m = re.search(r"([\u4e00-\u9fff]{2,}(?:路|街|道))", norm(a))
            if m and county:
                t = call_tool("search_transactions", {"county": county, "address": m.group(1), "limit": 3})
                if t:
                    try:
                        for it in json.loads(t).get("items", []):
                            town = it.get("town") or dist_from_addr(it.get("address_norm") or "")
                            if town: break
                    except Exception: pass
        DIST[x["lot_key"]] = town or ""
        if town: n += 1
    json.dump(DIST, open(path,"w"), ensure_ascii=False, indent=0)
    print("resolved", n, "total cached", len(DIST))
if __name__ == "__main__":
    main()
