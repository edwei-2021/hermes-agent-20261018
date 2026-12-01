#!/usr/bin/env python3
"""任務2 step: extract 使用分區/使用類別 for LAND lots from ToEstate auction notices.
Reads auction-watch.json (kind==land), calls get_foreclosure_notice per lot,
regex-extracts 使用分區 and 使用(地)類別, appends to ~/.hermes/data/auction_landuse.jsonl.
Incremental: skips lot_keys already present. Run before auction_report_gen.py."""
import json, os, re, subprocess, sys, time
from urllib.parse import unquote

URL = "https://toestate.tw/mcp"
DATA = os.path.expanduser("~/.hermes/data")
OUT = f"{DATA}/auction_landuse.jsonl"

def call_tool(name, arguments, tries=3):
    payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                          "params": {"name": name, "arguments": arguments}},
                         ensure_ascii=False)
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

def call_notice(lot_key, tries=3):
    return call_tool("get_foreclosure_notice", {"lot_key": lot_key}, tries)

def all_strings(obj):
    if isinstance(obj, str): yield obj
    elif isinstance(obj, dict):
        for v in obj.values(): yield from all_strings(v)
    elif isinstance(obj, list):
        for v in obj: yield from all_strings(v)

def extract(txt):
    try:
        txt = " ".join(all_strings(json.loads(txt)))
    except Exception:
        pass
    zone = cat = None
    CL = "[^\\s，。；、()（）]"
    ZONE_TAIL = "(?:\\([^)]{1,14}\\)|（[^）]{1,14}）)?"
    zpat = [r"使用分區[：:]\s*(%s{2,20}" + ZONE_TAIL + ")",
            r"使用分區為\s*(%s{2,20}" + ZONE_TAIL + ")",
            r"使用分區\s+(%s{2,20})",
            r"土地使用分區[：:]\s*(%s{2,20})"]
    cpat = [r"使用地?類別[：:]\s*(%s{2,15})",
            r"使用地?類別為\s*(%s{2,15})",
            r"使用地?類別\s+(%s{2,15})"]
    for p in zpat:
        m = re.search(p % CL, txt)
        if m: zone = m.group(1).strip(); break
    for p in cpat:
        m = re.search(p % CL, txt)
        if m: cat = m.group(1).strip(); break
    if zone and not cat:  # 合併寫法，例：特定農業區農牧用地
        m = re.match(r"^(.{2,12}?區)?([\u4e00-\u9fff]{1,8}用地)$", zone)
        if m and m.group(1): zone, cat = m.group(1), m.group(2)
    if not zone:
        m = re.search(r"(山坡地保育區|特定專業區|特定農業區|特定專用區|一般農業區|都市計畫土地\([^）)]{1,10}\)|風景區|保護區|住宅區|商業區|工業區|農業區)", txt)
        if m: zone = m.group(1)
    if not cat:
        m = re.search(r"(農牧用地|甲種建築用地|乙種建築用地|丙種建築用地|丁種建築用地|林業用地|交通用地|水利用地|國土保安用地|森林用地|遊憩用地|殯葬用地|雜項用地)", txt)
        if m: cat = m.group(1)
    rows = []  # 公告財產表：地號 面積 權利 價格 備考「分區、類別」
    for no, _sqm, note in re.findall(r"(\d{1,6}(?:-\d+)?)\s+(\d[\d,]{2,})\s+(?:全部|\d+/\d+)\s+[\d,]+元\s*備考\s*([\u4e00-\u9fff]+(?:區|用地)(?:、[\u4e00-\u9fff]+(?:區|用地))?)", txt):
        parts = note.split("、")
        z = parts[0] if parts[0].endswith("區") or "區" in parts[0] else None
        c2 = parts[1] if len(parts) > 1 else (None if z else parts[0])
        rows.append([no, z, c2])
    return zone, cat, rows

def land_db_lookup(addr):
    """備援：search_lands 地號資料庫（僅含有成交紀錄者）→ zoning_text/label。"""
    try:
        m = re.match(r"^(.{2,4}?[市縣])", addr)
        if not m: return None, None
        county = m.group(1).replace("臺", "台")
        rest = addr[m.end():]
        mt = re.match(r"(.+?[區鎮鄉])", rest)
        rest2 = rest[mt.end():] if mt else rest
        ms = re.search(r"([\u4e00-\u9fff]{1,6}段)\s*(?:([\u4e00-\u9fff]{1,6}小段))?", rest2)
        mn = re.search(r"(\d+(?:-\d+)?)(?:地號|號)", addr)
        if not ms or not mn: return None, None
        section = ms.group(1)[:-1]  # 去「段」
        subwant = ms.group(2)[:-2] if ms.group(2) else None  # 「二小段」→「二」
        land_no = mn.group(1)
        t = call_tool("search_lands", {"county": county, "section": section,
                                       "land_no": land_no, "limit": 20}, tries=2)
        if not t: return None, None
        items = json.loads(t).get("items", [])
        main, _, sub = land_no.partition("-")
        for it in items:
            lk = it.get("land_key", "").split("|")
            if len(lk) < 5: continue
            if str(it.get("land_no_main")) != main: continue
            if str(it.get("land_no_sub") or 0) != (sub or "0"): continue
            if subwant and lk[3] and lk[3] != subwant: continue
            zt = (it.get("zoning_text") or "").split("。")[0].strip()
            if ":" in zt: zt = zt.rsplit(":", 1)[-1].strip()
            if len(zt) <= 2 and it.get("zoning_label"):
                zt = it["zoning_label"]  # 「住」太短，用 label「住宅區」
            if " / " in zt:
                a, b = [s.strip() for s in zt.split(" / ", 1)]
                return (a or None), (b or None)
            if "/" in zt:
                a, b = [s.strip() for s in zt.split("/", 1)]
                if ("區" in a or "用地" in a) and ("區" in b or "用地" in b):
                    return (a or None), (b or None)
            return (zt or None), None
    except Exception:
        pass
    return None, None

W = json.load(open(f"{DATA}/auction-watch.json"))
done = set()
if os.path.exists(OUT):
    for line in open(OUT):
        try:
            r = json.loads(line)
            if "rows" in r and (r.get("zone") or r.get("cat") or r.get("tried")):
                done.add(r["lot_key"])  # 舊紀錄無 rows 欄者重跑補解析
        except Exception: pass
CITY = next((a for a in sys.argv[1:] if a.endswith(("市", "縣"))), None)
def in_city(x): return (not CITY) or (x.get("addr") or "").replace("臺", "台").startswith(CITY)
todo = [x for x in W["items"] if x["kind"] == "land" and x["lot_key"] not in done and in_city(x)]
print(f"land total {sum(1 for x in W['items'] if x['kind']=='land')}, already done {len(done)}, todo {len(todo)}", flush=True)
f = open(OUT, "a")
for n, x in enumerate(todo, 1):
    txt = call_notice(x["lot_key"])
    if txt is None:
        rec = {"lot_key": x["lot_key"], "status": "fetch_failed"}
    else:
        zone, cat, rows = extract(txt)
        src = "notice" if (zone or cat) else None
        if not zone:
            z2, c2 = land_db_lookup(x.get("addr", ""))
            if z2 or c2:
                zone, cat = zone or z2, cat or c2
                src = "land_db"
        rec = {"lot_key": x["lot_key"], "status": "ok", "zone": zone, "cat": cat,
               "rows": rows, "src": src, "tried": True}
    f.write(json.dumps(rec, ensure_ascii=False) + "\n"); f.flush()
    if n % 20 == 0: print(f"{n}/{len(todo)}", flush=True)
    time.sleep(0.4)
f.close()
print("ALL DONE", flush=True)
