#!/usr/bin/env python3
"""任務2：從拍賣公告 PDF「附表」解析建物權利範圍＋是否含土地。
MCP facts 缺建物權利範圍（公寓華廈土地持分小≠整件持分，建物可能全部），以公告附表為準。
土地持分以 API facts.land[].rrange 為準（已驗證與公告一致），此處只取 has_land 旗標。
用法：python3 auction_notice_scan.py [城市]   （需 pypdf → 用 Hermes python 執行）
輸出 ~/.hermes/data/auction_notice.jsonl（增量）：
  {lot_key, building_rranges:[...], has_land:bool, has_building:bool, status}
"""
import io, json, os, re, subprocess, sys, time

URL = "https://toestate.tw/mcp"
DATA = os.path.expanduser("~/.hermes/data")
OUT = f"{DATA}/auction_notice.jsonl"
W = json.load(open(f"{DATA}/auction-watch.json"))
items = W["items"]
CITY = next((a for a in sys.argv[1:] if a.endswith(("市", "縣"))), None)
def in_city(x): return (not CITY) or (x.get("addr") or "").replace("臺", "台").startswith(CITY)

done = set()
if os.path.exists(OUT):
    for line in open(OUT):
        try:
            r = json.loads(line)
            if r.get("status") != "parse_failed":  # PDF 429 造成的 parse_failed 要重跑
                done.add(r["lot_key"])
        except Exception: pass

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

def get_pdf(url, tries=2):
    # PDF 端點有 429 限流（連續下載 ~280 件後全線 429，且是長效配額、短時間解不開）：
    # 只輕退避重試 2 次，配額沒開就快速讓位給斷路器，不要狂打端點延長封鎖
    for t in range(tries):
        try:
            r = subprocess.run(["curl","-sS","-L","-A","Mozilla/5.0","--max-time","60",url], capture_output=True, timeout=90)
            if r.stdout[:4] == b"%PDF": return r.stdout
            if b"429" in r.stdout[:200] or b"Too Many" in r.stdout[:200]:
                time.sleep(30*(t+1)); continue
        except Exception:
            pass
        time.sleep(2+t*3)
    return None

FRAC = re.compile(r"(公同共有|分別共有)?(全部|\d+\s*分之\s*\d+|\d+/\d+)")
def toks(part):
    # 在「空白正規化為單一格」的原文上擷取：分子以空白為界，不會誤吃價格
    out = []
    for m in FRAC.finditer(part):
        tok = (m.group(1) or "") + re.sub(r"\s+", "", m.group(2))
        out.append(tok)
    return out

def parse_notice_pdf(data):
    from pypdf import PdfReader
    rd = PdfReader(io.BytesIO(data))
    pages = [(p.extract_text() or "") for p in rd.pages]
    start = next((i for i, t in enumerate(pages) if "財產所有人" in t), None)
    if start is None:
        return None
    # 表格從「財產所有人」頁起，到最後一頁含表格特徵者（多頁附表會重複表頭）
    end = start
    for i in range(start, len(pages)):
        f = re.sub(r"\s+", "", pages[i])
        if "權利範圍" in f or "地號" in f or "建號" in f:
            end = i
    norm = re.sub(r"[\s\xa0]+", " ", "".join(pages[start:end+1]))
    def find(pat, frm=0):
        m = re.search(pat, norm[frm:])
        return frm + m.start() if m else -1
    # 土地段：第一個「平方公尺」之後到第一個「備考/基地坐落」→ 只判斷有無土地列
    ls = find(r"平方公尺")
    ls = ls + len("平方公尺") if ls != -1 else -1
    has_land = False
    if ls != -1:
        le_c = [i for i in (find(r"基\s*地\s*坐\s*落", ls), find(r"備\s*考", ls)) if i != -1]
        land_part = norm[ls:min(le_c)] if le_c else norm[ls:ls+400]
        has_land = bool(re.search(r"地號|\d+\s*分之\s*\d+|全部", land_part))
    # 建物段：「建物門牌/基地坐落」起，到「點交情形」止（無則到文末）
    bs = find(r"建\s*物\s*門\s*牌")
    if bs == -1: bs = find(r"基\s*地\s*坐\s*落")
    has_building = bs != -1
    bld = []
    if has_building:
        be = find(r"點\s*交\s*情\s*形", bs)
        bld = toks(norm[bs:be if be != -1 else len(norm)])
    return {"building_rranges": bld, "has_land": has_land, "has_building": has_building}

todo = [x for x in items if x["lot_key"] not in done and in_city(x)]
print(f"total {len(items)}, done {len(done)}, todo {len(todo)}", flush=True)
out = open(OUT, "a")
consec_fail = 0
for i, x in enumerate(todo, 1):
    rec = {"lot_key": x["lot_key"]}
    d = analyze(x["lot_key"])
    n = (d or {}).get("notice") or {}
    purl = n.get("archive_url") or n.get("pdf_url")
    if not purl:
        rec["status"] = "no_pdf"
    else:
        data = get_pdf(purl)
        parsed = parse_notice_pdf(data) if data else None
        if parsed: rec.update(parsed); rec["status"] = "ok"
        else: rec["status"] = "parse_failed"
    out.write(json.dumps(rec, ensure_ascii=False) + "\n"); out.flush()
    # 斷路器：連續 5 件 parse_failed＝PDF 配額被封，停止狂打（明天配額重置再跑）
    consec_fail = consec_fail + 1 if rec["status"] == "parse_failed" else 0
    if consec_fail >= 5:
        print(f"BLOCKED-ABORT at {i}/{len(todo)} (5 consecutive PDF failures)", flush=True)
        break
    if i % 10 == 0: print(f"{i}/{len(todo)}", flush=True)
    time.sleep(1.2)   # PDF 端點限流：0.2s 太急，約 280 件後 429
print("ALL DONE", flush=True)
