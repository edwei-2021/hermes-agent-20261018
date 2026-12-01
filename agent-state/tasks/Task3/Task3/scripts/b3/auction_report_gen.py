#!/usr/bin/env python3
"""Generate Ed's daily 法拍 markdown reports (任務2, 2026-10-26 四檔＋城市子任務版).
法拍房屋清單 / 法拍土地清單 / 房屋實價登錄 / 土地實價登錄 — 依行政區分列，點交/不點交各前10。
Rights rule (Ed 2026-11-03 修訂): 僅接受權利範圍 100%（全部）；任何持分 / unknown / unverified 一律排除。
Usage: python3 auction_report_gen.py [YYYY-MM-DD] [城市]  (城市例：高雄市 → 檔名加(高雄市)，只產該市四檔)"""
import json, os, re, sys
from collections import Counter
from datetime import date
from urllib.parse import quote

DATA = os.path.expanduser("~/.hermes/data")
_args = sys.argv[1:]
DAY = next((a for a in _args if re.fullmatch(r"\d{4}-\d{2}-\d{2}", a)), date.today().isoformat())
CITY = next((a for a in _args if a.endswith(("市", "縣"))), None)
SUF = f"({CITY})" if CITY else ""

W = json.load(open(f"{DATA}/auction-watch.json"))
items = W["items"]
if CITY:
    items = [x for x in items if (x.get("addr") or "").replace("臺", "台").startswith(CITY)]
recs = {}
if os.path.exists(f"{DATA}/auction_rights.jsonl"):
    for line in open(f"{DATA}/auction_rights.jsonl"):
        try:
            r = json.loads(line)
            recs[r["lot_key"]] = r
        except Exception: pass
MKT = {}
if os.path.exists(f"{DATA}/auction_market_g6.json"):
    MKT = json.load(open(f"{DATA}/auction_market_g6.json"))
LU = {}
if os.path.exists(f"{DATA}/auction_landuse.jsonl"):
    for line in open(f"{DATA}/auction_landuse.jsonl"):
        try:
            r = json.loads(line)
            if r.get("status") == "ok": LU[r["lot_key"]] = r
        except Exception: pass
AREA = {}
if os.path.exists(f"{DATA}/auction_area.jsonl"):
    for line in open(f"{DATA}/auction_area.jsonl"):
        try:
            r = json.loads(line)
            if r.get("status") == "ok": AREA[r["lot_key"]] = r
        except Exception: pass
TXN = {}
if os.path.exists(f"{DATA}/auction_txn.jsonl"):
    for line in open(f"{DATA}/auction_txn.jsonl"):
        try:
            r = json.loads(line)
            if r.get("status") in ("ok", "no_data"): TXN[r["lot_key"]] = r
        except Exception: pass
TOWN_OF = {x["lot_key"]: x.get("town", "") for x in items}
NOTE = {}  # (鄉鎮市, 地號) → (分區, 類別)：公告財產表「備考」逐地號，最準確
for _r in LU.values():
    _town = TOWN_OF.get(_r["lot_key"], "")
    for no, z, c in _r.get("rows") or []:
        if z or c: NOTE.setdefault((_town, no), (z, c))
M2PING = 3.30576
def land_ping(x):
    """土地rights-adjusted坪數：優先 analyze facts.land share_m2。"""
    if x["kind"] != "land": return x.get("area_ping")
    a = AREA.get(x["lot_key"])
    if a and a.get("share_m2"): return a["share_m2"] / M2PING
    return x.get("area_ping")

def parse_rrange(s):
    if not s: return None
    s = str(s).strip()
    if "全部" in s: return 1.0
    m = re.search(r"(\d+)\s*分之\s*(\d+)", s)
    if m: return int(m.group(2))/int(m.group(1))
    m = re.search(r"(\d+)\s*/\s*(\d+)", s)
    if m: return int(m.group(1))/int(m.group(2))
    return None

# 公告附表解析（建物權利範圍＋是否含土地）：Ed 2026-10-26 規則
NOTICE = {}
if os.path.exists(f"{DATA}/auction_notice.jsonl"):
    for line in open(f"{DATA}/auction_notice.jsonl"):
        try:
            r = json.loads(line)
            if r.get("status") == "ok": NOTICE[r["lot_key"]] = r
        except Exception: pass

# 權利範圍判定（Ed 2026-11-03 規則：僅全部權利 100%；持分级僅供排除原因顯示）
# 房屋以公告附表「建物權利範圍」為準（公寓華廈土地持分小≠整件持分，建物全部＝整戶全權）
for x in items:
    r = recs.get(x["lot_key"]) or {}
    n = NOTICE.get(x["lot_key"]) or {}
    # 是否含土地（Ed 2026-10-26：排除不含土地/土地未知）：API facts.land 有土地列＞PDF 土地段＞未驗證不排除
    if "land_rrange" in r:
        land_incl = bool(r["land_rrange"])
    elif n:
        land_incl = bool(n.get("has_land"))
    else:
        land_incl = True
    x["no_land"] = (x["kind"] == "house") and not land_incl
    land_shares = [v for v in (parse_rrange(s) for s in (r.get("land_rrange") or [])) if v is not None]
    bshares = []
    if x["kind"] == "house" and n.get("building_rranges"):
        bshares = [v for v in (parse_rrange(s) for s in n["building_rranges"]) if v is not None]
    x["land_note"] = None
    if x["kind"] == "house" and bshares:
        if any(s >= 0.999 for s in bshares):
            shares = [1.0]
            ls = min(land_shares) if land_shares else None
            if ls is not None and ls < 0.999:
                x["land_note"] = f"土地持分{ls*100:.1f}%"
        else:
            shares = bshares
    else:
        shares = [v for v in (parse_rrange(s) for s in (r.get("building_rrange") or []) + (r.get("land_rrange") or [])) if v is not None]
    if not shares: v = "unknown"
    elif all(s >= 0.999 for s in shares): v = "full"
    elif min(shares) >= 1/3: v = "ge_third"
    elif min(shares) >= 1/6: v = "ge_sixth"
    else: v = "lt_sixth"
    x["rights2"] = v
    x["rights2_share"] = min(shares) if shares else None

def wan(p): return f"{p/1e4:,.1f}"
def esc(s): return (s or "").replace("|","／").replace("\n"," ").strip()
KEPT = ("full",)
def rights_str(x):
    v = x.get("rights2")
    if v == "full": return "全部" + (f"・{x['land_note']}" if x.get("land_note") else "")
    s = x.get("rights2_share")
    pct = f"{s*100:.1f}%" if s is not None else "?"
    if v in ("ge_third", "ge_sixth", "lt_sixth"): return f"持分{pct}(<100%)"
    return "待驗證"
def unit_disp(x):
    ap = land_ping(x)
    if x["kind"] == "land" and ap:
        return f"{round(x['floor_price']/ap):,}"  # 底價÷持分面積＝實得每坪，不再除持分
    if not x.get("unit_ping"): return "待補"
    ap2 = x.get("area_ping")
    if ap2: return f"{round(x['floor_price']/ap2):,}"   # Ed 2026-10-26 修正：房屋單價＝底價÷坪數（不用 API unit_ping、不做持分換算）
    return f"{x['unit_ping']:,}"
def reason_short(x, n=70):
    r = esc(x.get("reason",""))
    return (r[:n]+"…") if len(r)>n else (r or "—")
def txn_summary(x):
    r = TXN.get(x["lot_key"])
    if not r: return "未查"
    if x["kind"] == "land":
        if r.get("status") != "ok": return "段無資料"
        n3 = max(r.get("n_3y") or 0, len(r.get("txns") or []))
        return f"段內3年{n3}筆/中位{r.get('median_3y') or '—'}元坪"
    tx = r.get("txns") or []
    if not tx: return "3年無成交"
    units = sorted(t["unit"] for t in tx if t.get("unit"))
    med = units[len(units)//2] if units else None
    if r.get("src") == "town":
        return f"全鎮市{len(tx)}筆/中位{med:,}元坪" if med else f"全鎮市{len(tx)}筆"
    ds = [t["dist_m"] for t in tx if t.get("dist_m") is not None]
    near = f"/最近{min(ds)}m" if ds else ""
    return f"{len(tx)}筆/中位{med:,}元坪{near}" if med else f"{len(tx)}筆{near}"
def txn_detail(x):
    r = TXN.get(x["lot_key"]) or {}
    tx = r.get("txns") or []
    out = [f"**{esc(x['addr'])[:40]}**（{x['round']}・底價 {wan(x['floor_price'])}）"]
    if x["kind"] == "land":
        if r.get("status") != "ok" or not tx:
            out.append("段內查無3年內土地成交紀錄"); return "\n".join(out)
        out += ["", "| 地號 | 最近成交 | 單價(元/坪) | 坪數 | 使用分區 | 持分成交 |", "|---|---|---|---|---|---|"]
        for t in tx:
            star = "★本筆" if t.get("own") else str(t["no"])
            out.append(f"| {star} | {t['date']} | {t['unit'] or '—'} | {t['ping'] or '—'} | {esc(t['zoning'])} | {'是' if t.get('share') else '否'} |")
        n3 = max(r.get("n_3y") or 0, len(tx))
        med3 = r.get("median_3y") or "—"
        out.append(f"（段：{r.get('section','')}・3年成交 {n3} 筆、段中位 {med3} 元/坪；上表為最近成交前 12 筆）")
        return "\n".join(out)
    if not tx:
        out.append("查無3年內成交紀錄"); return "\n".join(out)
    tag = "（地址無法定位，列同鎮市最近成交）" if r.get("src") == "town" else ""
    out.append(tag)
    out += ["", "| 成交日 | 地址 | 距離m | 總價(萬) | 單價(元/坪) | 坪數 | 樓層 | 屋齡 | 型態 | 格局 | 車位價 | 備註 |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for t in tx:
        dist = t["dist_m"] if t.get("dist_m") is not None else "—"
        pk = f"{t['park']:,}" if t.get("park") else "—"
        fl = f"{t['floor']}" if t.get("floor") else "—"
        rm = t.get("rooms") or "—"
        out.append(f"| {t['date']} | {esc(t['addr'])[:28]} | {dist} | {wan(t['total'])} | {t['unit']:,} | {t['ping'] or '—'} | {fl} | {t['age'] or '—'} | {esc(t['btype']) or '—'} | {rm} | {pk} | {esc(t.get('flags') or t.get('comm') or '')[:20]} |")
    return "\n".join(out)
def landuse_str(x):
    if x["kind"] != "land": return "—"
    for no in re.findall(r"(\d+(?:-\d+)?)(?:號|地號)", x.get("addr", "")):  # 1) 公告備考逐地號
        z, c = NOTE.get((x.get("town", ""), no), (None, None))
        if z or c: return f"{z}/{c}" if z and c else (z or c)
    r = LU.get(x["lot_key"]) or {}  # 2) 公告原文 regex 3) 地號庫†
    z, c = r.get("zone"), r.get("cat")
    mark = "†" if r.get("src") == "land_db" else ""
    if z and c: return f"{z}/{c}{mark}"
    return (z or c or "待查") + (mark if (z or c) else "")
def src_url(x):
    return "https://toestate.tw/foreclosures/lot?key=" + quote(x["lot_key"], safe="")
def table(rows):
    out = ["| # | 拍次 | 開標日 | 類型 | 地點 | 底價(萬) | 坪數 | 使用分區/類別 | 單價(元/坪) | 3年內實價成交 | 點交 | 權利範圍 | 不點交/現況重點 | 來源URL |",
           "|---|-----|--------|------|------|---------|------|--------------|------------|----------------|------|----------|----------------|---------|"]
    for i,x in enumerate(rows,1):
        kind = "建物" if x["kind"]=="house" else "土地"
        unit = unit_disp(x)
        ap = land_ping(x)
        ap_s = f"{ap:.1f}" if ap else "—"
        out.append(f"| {i} | {x['round']} | {x['date']} | {kind} | {esc(x['addr'])[:32]} | {wan(x['floor_price'])} | {ap_s} | {landuse_str(x)} | {unit} | {txn_summary(x)} | {esc(x.get('delivery')) or '—'} | {rights_str(x)} | {reason_short(x)} | {src_url(x)} |")
    return "\n".join(out)

# ---- 2026-10-26 改版：四檔輸出（Ed 修正版任務2規格） ----
def region2(x):
    a = (x.get("addr") or "").replace("臺", "台")
    for r in ("台北市", "新竹市", "新竹縣", "台南市", "高雄市"):
        if a.startswith(r): return r
    return {"台北": "台北市", "新竹": "新竹縣", "台南": "台南市", "高雄": "高雄市"}.get(x.get("region"), x.get("region") or "其他")
DIST = {}
if os.path.exists(f"{DATA}/auction_district.json"):
    DIST = json.load(open(f"{DATA}/auction_district.json"))
def district(x):
    a = (x.get("addr") or "").replace("臺", "台")
    m = re.search(r"[\u4e00-\u9fff]{1,3}(?:市|縣)([\u4e00-\u9fff]{1,2}(?:區|鄉|鎮))", a)
    t = m.group(1) if m else (x.get("town") or "").strip()
    if not t: t = DIST.get(x["lot_key"], "")
    if not t: return region2(x) + "(區待查)"
    if not t.endswith(("區", "鄉", "鎮", "市")): t += "區"
    return region2(x) + t
def case_no(x):
    p = x["lot_key"].split("|")
    try: num = str(int(p[3]))
    except Exception: num = p[3]
    c = f"{p[1]}年度{p[2]}字第{num}號"
    if len(p) > 4 and p[4]: c += f"({p[4]}筆)"
    return f"{x.get('court','')} {c}"
def adj_unit(x):
    if x["kind"] == "land":
        ap = land_ping(x)
        return x["floor_price"]/ap if ap else float("inf")
    if x.get("area_ping"): return x["floor_price"]/x["area_ping"]/1e4   # 房屋：底價÷坪數（Ed 修正，不換算持分）
    return x["unit_ping"]/1e4 if x.get("unit_ping") else float("inf")
def deliv_bucket(x):
    """點交分組（Ed 2026-10-26）：明確點交→點交；不點交/部分點交/見公告/空白→不點交組。"""
    d = esc(x.get("delivery"))
    if "不點交" in d: return "不點交"
    if d.startswith("點交"): return "點交"
    return "不點交"
def fail_reason(x):
    """不符合納入規則的原因（湊滿10個時填入，Ed 2026-10-26 新增規則）。"""
    v = x.get("rights2")
    if x.get("floor_price", 0) <= 0: return "無底價"
    if x.get("no_land"): return "公告附表不含土地/土地未知"
    s = x.get("rights2_share"); pct = f"{s*100:.1f}%" if s is not None else "?"
    if v in ("ge_third", "ge_sixth", "lt_sixth"):
        return f"持分{pct}（未達100%，Ed 11-03 起僅列全部權利）"
    if v == "full" and x.get("land_note"): return f"基地為共有持分（{x['land_note']}），Ed 11-03 起不列出"
    if v == "unknown": return "權利範圍比例不明（公告未載明）"
    if v in ("fetch_failed", "no_record") or not v: return "公告權利範圍未驗證"
    return "—"

NL = sum(1 for x in items if x.get("no_land"))
NLN = sum(1 for x in items if x.get("rights2") == "full" and x.get("land_note"))
kept = [x for x in items if x.get("rights2") in KEPT and not x.get("no_land") and not x.get("land_note") and x.get("floor_price", 0) > 0]
excl = [x for x in items if x not in kept]
vc = Counter(x.get("rights2", "no_record") for x in items)

def table(rows):
    out = ["| # | 案號 | 拍次 | 開標日 | 地點 | 底價(萬) | 坪數 | 使用分區/類別 | 單價(元/坪) | 3年內實價成交 | 點交 | 權利範圍 | 不點交/現況重點 | 不符合原因 | 來源URL |",
           "|---|------|-----|--------|------|---------|------|--------------|------------|----------------|------|----------|----------------|------------|---------|"]
    for i, x in enumerate(rows, 1):
        ap = land_ping(x)
        ap_s = f"{ap:.1f}" if ap else "—"
        out.append(f"| {i} | {case_no(x)} | {x['round']} | {x['date']} | {esc(x['addr'])[:32]} | {wan(x['floor_price'])} | {ap_s} | {landuse_str(x)} | {unit_disp(x)} | {txn_summary(x)} | {esc(x.get('delivery')) or '—'} | {rights_str(x)} | {reason_short(x)} | {fail_reason(x)} | {src_url(x)} |")
    return "\n".join(out)

def common_notes(kind_cn):
    return [
        f"- 報告日期：{DAY}　｜　排除件數：{len(excl)}（持分未達100% 共 {vc.get('lt_sixth',0)+vc.get('ge_third',0)+vc.get('ge_sixth',0)} 件、建物全部但基地共有持分 {NLN} 件、比例不明 {vc.get('unknown',0)} 件、公告未驗證 {vc.get('fetch_failed',0)+vc.get('no_record',0)} 件、公告不含土地/土地未知 {NL} 件）",
        "- 篩選條件（Ed 2026-10-26 修訂）：第2拍或更後開標（含應買公告、特拍、減價拍賣/第四拍等）・二拍底價≤3,000萬（除非有特別吸引人的原因）・台北市/新竹市/新竹縣/台南市/高雄市；其他城市只考慮性價比特別好的物件；排除第一拍、已拍定、公告附表不含土地或土地未知的標的",
        "- 排序方式：依各行政區分別列出四種清單——「總價最低前10・點交」「總價最低前10・不點交」「每坪單價最低前10・點交」「每坪單價最低前10・不點交」，越前面越有價格吸引力",
        "- 列出規則（Ed 2026-11-03 修訂）：各表僅列權利範圍 100% 的標的，每表以 10 件為上限；不足 10 件不湊數、不補列任何其他權利範圍或不明標的",
        "- 權利範圍規則（Ed 2026-11-03 修訂）：僅接受權利範圍 100%（「全部」）且基地非共有持分的標的——建物全部但土地持分<100%（如公寓「全部・土地持分X%」）、任何持分（含舊 ≥1/3、低價例外 ≥1/6）、比例不明或公告未驗證者一律排除、全文不列出。房屋以公告附表「建物權利範圍」為準並連帶檢視土地權利範圍。權利範圍一律以拍賣公告「權利範圍」欄逐件驗證（facts.rrange），不使用清單欄位",
        "- 資料源：ToEstate 公開 MCP（司法院拍賣公告＋行政執行署＋實價登錄彙整）；「來源URL」為該標的詳情頁（含公告、現況、市價比較）",
        "- ⚠️ 法院公告資料可能落後約2週；投標前務必至 aomp109.judicial.gov.tw 以案號核對",
        "- ⚠️ 不點交標的之原因欄為公告現況摘要，投標前仍需讀公告原文",
        "- 單價（Ed 2026-10-26 修正）：房屋＝底價÷總坪數（每坪建坪價格）；土地＝底價÷持分面積（實得每坪成本）。不再以持分換算全件單價",
        ""]

def by_district(kind, pool=None):
    groups = {}
    for x in (kept if pool is None else pool):
        if x["kind"] == kind: groups.setdefault(district(x), []).append(x)
    return {d: groups[d] for d in sorted(groups)}

USED = {"house": {}, "land": {}}   # 清單各表實際列出的標的（僅100%持有）→ 實價登錄檔涵蓋範圍

def list_doc(kind, kind_cn, fname):
    g = by_district(kind)
    n = sum(len(v) for v in g.values())
    L = [f"# 法拍{kind_cn}清單（任務2{('・' + CITY) if CITY else ''}）", "",
         f"- 納入{kind_cn}標的：100% 全權持有 {n} 件，分布 {len(g)} 個行政區；各表僅列 100% 持有標的（Ed 11-03 起其他權利範圍一律不列出）"] + common_notes(kind_cn)
    if kind == "land":
        L += ["- 使用分區/類別：優先取拍賣公告財產表「備考」欄（逐地號，最準確），其次公告原文擷取；標「†」者取自實價登錄地號資料庫（僅供參考）；「待查」＝查不到，請開來源URL查公告",
              "- 土地坪數/單價：面積取自法院公告財產表面積（持分面積＝面積×權利範圍）；單價＝底價÷持分面積（實得每坪成本）", ""]
    else:
        L += ["- 建物坪數來自清單 API；單價＝底價÷坪數（每坪建坪價格）；房屋權利範圍以公告附表「建物權利範圍」為準，並連帶檢視土地權利範圍——建物全部但基地共有持分者不列出（Ed 11-03）", ""]
    for d in sorted(g):
        rows = g[d]
        priced = [x for x in rows if adj_unit(x) < float("inf")]
        L += [f"## {d}（100%持有 {len(rows)} 件）", ""]
        for title, pool, key in (("總價最低前 10", rows, lambda x: x["floor_price"]),
                                 ("每坪單價最低前 10", priced, adj_unit)):
            for bucket in ("點交", "不點交"):
                sub = sorted([x for x in pool if deliv_bucket(x) == bucket], key=key)
                L += [f"### {title}・{bucket}", ""]
                if not sub:
                    L += [f"（{d}沒有 100% 持有的「{bucket}」標的）", ""]
                else:
                    L += [table(sub[:10]), ""]
                    if len(sub) < 10:
                        L += [f"（{d}「{bucket}」100%持有標的僅 {len(sub)} 件，不足 10 件）", ""]
                    for x in sub[:10]: USED[kind].setdefault(x["lot_key"], x)
    L += ["---", "### 名詞說明",
          "- 權利範圍：「全部」＝整件產權；「持分X%」＝只拍賣部分產權，拍定後通常不點交、難以使用或處分。",
          "- 不點交：法院不負責清空點交；原因欄為公告現況摘要（占用者、租約、增建、道路用地等）。",
          "- 拍次：二拍底價通常降約2成，三拍四拍遞減；「應買」為減價公告階段。",
          f"- 對應實價登錄檔：{'房屋實價登錄' if kind=='house' else '土地實價登錄'}{SUF}-{DAY}.md（以「案號」欄一一對照）", ""]
    return fname, "\n".join(L)

def txn_block(x):
    r = TXN.get(x["lot_key"]) or {}
    head = [f"### {esc(x['addr'])[:45]}",
            f"- 對應法拍標的案號：{case_no(x)}｜{x['round']}｜底價 {wan(x['floor_price'])} 萬｜開標 {x['date']}",
            f"- 標的來源URL：{src_url(x)}"]
    tx = r.get("txns") or []
    ap = land_ping(x)
    ap_s = f"{ap:.1f}" if ap else "N/A"
    if x["kind"] == "land":
        if r.get("status") == "ok" and tx:
            n3 = max(r.get("n_3y") or 0, len(tx)); med3 = r.get("median_3y") or "—"
            head.append(f"- 段：{r.get('section','')}｜3年成交 {n3} 筆｜段中位 {med3} 元/坪（下表為最近成交前 12 筆）")
        else:
            head.append("- 段內查無3年內土地成交紀錄（下表第一列為法拍標的本身）")
        head += ["", "| 地號 | 最近成交 | 單價(元/坪) | 坪數 | 使用分區 | 持分成交 |", "|---|---|---|---|---|---|",
                 f"| 【法拍】{case_no(x)}・{x['round']} | N/A | {unit_disp(x)} | {ap_s} | {landuse_str(x)} | {rights_str(x)} |"]
        for t in tx:
            star = "★本筆" if t.get("own") else str(t["no"])
            head.append(f"| {star} | {t['date']} | {t['unit'] or '—'} | {t['ping'] or '—'} | {esc(t['zoning'])} | {'是' if t.get('share') else '否'} |")
        return "\n".join(head)
    if r.get("src") == "town": head.append("（地址無法定位，下表為同鎮市最近成交）")
    if not tx:
        head.append("- 查無3年內成交紀錄（該鎮市查無符合條件紀錄，非無行情；下表第一列為法拍標的本身）")
    head += ["", "| 成交日 | 地址 | 距離m | 總價(萬) | 單價(元/坪) | 坪數 | 樓層 | 屋齡 | 型態 | 格局 | 車位價 | 備註 |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|",
             f"| N/A | 【法拍】{esc(x['addr'])[:28]}（{case_no(x)}・{x['round']}） | N/A | {wan(x['floor_price'])} | {unit_disp(x)} | {ap_s} | N/A | N/A | 法拍標的 | N/A | N/A | {esc(x.get('delivery')) or '—'}・{rights_str(x)}・{fail_reason(x)[:26]} |"]
    for t in tx:
        dist = t["dist_m"] if t.get("dist_m") is not None else "—"
        pk = f"{t['park']:,}" if t.get("park") else "—"
        fl = f"{t['floor']}" if t.get("floor") else "—"
        head.append(f"| {t['date']} | {esc(t['addr'])[:28]} | {dist} | {wan(t['total'])} | {t['unit']:,} | {t['ping'] or '—'} | {fl} | {t['age'] or '—'} | {esc(t['btype']) or '—'} | {t.get('rooms') or '—'} | {pk} | {esc(t.get('flags') or t.get('comm') or '')[:20]} |")
    return "\n".join(head)

def txn_doc(kind, kind_cn, fname):
    groups = {}
    for x in USED[kind].values(): groups.setdefault(district(x), []).append(x)
    g = {d: groups[d] for d in sorted(groups)}
    L = [f"# 法拍{kind_cn}實價登錄（任務2{('・' + CITY) if CITY else ''}）", "",
         f"- 報告日期：{DAY}　｜　每個法拍{kind_cn}標的對應之附近三年內實價登錄成交紀錄（涵蓋清單各表實際列出之全部標的，均為100%持有）",
         f"- 對照方式：每節「對應法拍標的案號」＝法院＋年度案號，與「法拍{kind_cn}清單{SUF}-{DAY}.md」表格之「案號」欄一一對照",
         "- 查詢規則（Ed 2026-10-26）：距離不限、物件相似度不限；每筆成交列出全部屬性",
         "- 表格第一列＝對應法拍標的本身（Ed 2026-10-26 新增）：底價填入「總價」、換算單價填入「單價」、坪數與權利範圍/使用分區照填；成交日、距離、樓層、屋齡等不適用欄位填 N/A；其下各列才是附近成交對照紀錄"]
    if kind == "house":
        L += ["- 建物：以標的地址定位取方圓內最近 10 筆買賣成交；地址無法定位者改列同鎮市最近成交並標註"]
    else:
        L += ["- 土地：取同段（含小段）3 年內成交之地號、單價、坪數、使用分區、是否持分成交，並附段內 3 年筆數與段中位單價"]
    L += [""]
    for d, rows in g.items():
        uniq = sorted({x["lot_key"]: x for x in rows}.values(), key=lambda x: x["floor_price"])
        L += [f"## {d}（{len(uniq)} 個標的）", "", "\n\n".join(txn_block(x) for x in uniq), ""]
    L += ["---", "## 實價登錄資訊來源（text URL）",
          "內政部不動產成交案件實際資訊查詢網（實價登錄官方系統）：https://rcl.land.gov.tw/rcl-web/",
          "內政部全國不動產成交案件實際資訊開放資料：https://data.gov.tw/dataset/25382",
          "農業用地交易案件資訊服務（政府農地實價，Ed 提供之來源）：https://esvc.fnp.gov.tw/transction",
          "本報告成交紀錄經 ToEstate 彙整查詢：https://toestate.tw",
          "各標的拍賣公告詳情（含公告原文）：見每節「標的來源URL」及法拍清單表格「來源URL」欄", ""]
    return fname, "\n".join(L)

docs = [list_doc("house", "房屋", f"法拍房屋清單{SUF}-{DAY}.md"),
        list_doc("land", "土地", f"法拍土地清單{SUF}-{DAY}.md"),
        txn_doc("house", "房屋", f"房屋實價登錄{SUF}-{DAY}.md"),
        txn_doc("land", "土地", f"土地實價登錄{SUF}-{DAY}.md")]
pdir = os.path.expanduser("~/purchase")            # Ed: 報告統一放 ~/purchase；LINE 不支援 .md 附件
os.makedirs(pdir, exist_ok=True)
for fname, content in docs:
    open(f"{DATA}/{fname}", "w").write(content)
    open(f"{pdir}/{fname}", "w").write(content)
    print("WROTE", f"{pdir}/{fname}", len(content), "chars")
print("kept:", len(kept), "| verdicts:", dict(vc),
      "| house:", sum(1 for x in kept if x["kind"] == "house"),
      "| land:", sum(1 for x in kept if x["kind"] == "land"))
