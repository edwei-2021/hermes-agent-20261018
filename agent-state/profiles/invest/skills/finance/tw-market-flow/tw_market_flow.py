#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""台股大盤+個股 成交與法人資金流向掃描（TWSE+TPEx 官方來源）
資料來源（皆公開、可檢核）：
  A) TWSE 三大法人買賣超(億元,大盤,每日) https://www.twse.com.tw/rwd/IIH/market/foreign?start=&end=  (投資資訊中心IIH2)
  B) TWSE 大盤統計(成交量/金額,每日)     https://www.twse.com.tw/exchangeReport/MI_INDEX?response=json&date=&type=ALLBUT0999
  C) TPEx 三大法人買賣超股數(每日,個股級) https://www.tpex.org.tw/web/stock/3insti/daily_trade/3itrade_hedge_result.php (需 curl_cffi 過 Cloudflare)
  D) 個股成交量/金額(TWSE+TPEx)          FinMind TaiwanStockPrice (免token)
輸出：客觀統計文字 + macro/tw_flow.json（供 fini_scan / macro HTML）
限制：TPEx 大盤成交「金額」無官方可抓端點 → 以大盤金額=證交所計，櫃買金額缺項老實標示。
"""
import json, os, re, subprocess, sys, datetime, calendar

HOME = os.path.expanduser("~/.hermes/profiles/invest")
MACRO = os.path.join(HOME, "macro")
HIST_F = os.path.join(MACRO, "tw_flow_hist.json")
TPEX_HIST_F = os.path.join(MACRO, "tw_tpex_hist.json")
STOCK_DIR = os.path.join(MACRO, "tpex_stock")
OUT_F = os.path.join(MACRO, "tw_flow.json")

def curl(url, timeout=25):
    cmd = ["curl", "-sS", "--http1.1", "--doh-url", "https://1.1.1.1/dns-query",
           "-m", str(timeout), "-A", "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
           "-H", "Accept: application/json", url]
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 10).stdout
    except Exception:
        return ""

def roc_date(d):  # 2026-11-25 -> 115/11/25
    return "%d/%02d/%02d" % (d.year - 1911, d.month, d.day)

def num(s):
    try:
        return float(str(s).replace(",", ""))
    except Exception:
        return None

def tpex_session():
    try:
        from curl_cffi import requests as cr
        return cr.Session(impersonate="chrome124", timeout=30)
    except Exception:
        return None

# ---------- 抓取 ----------
def fetch_iih(days=380):
    """TWSE 三大法人買賣超金額(億元). 回傳 [(date, fg, tr, pr, total)] 與交易日历"""
    end = datetime.date.today()
    start = end - datetime.timedelta(days=days)
    u = ("https://www.twse.com.tw/rwd/IIH/market/foreign?start=%s&end=%s"
         % (start.strftime("%Y%m%d"), end.strftime("%Y%m%d")))
    d = None
    for _attempt in range(6):  # IIH 端點間歇回傳「網站維護中」HTML，需重試
        raw = curl(u)
        try:
            d = json.loads(raw)
            break
        except Exception:
            import time
            time.sleep(2)
    if d is None:
        return [], []
    f = d.get("foreign") or {}
    cats = [str(c) for c in f.get("categories") or []]
    series = {s["name"]: s["data"] for s in f.get("series") or []}
    out = []
    names = ["外資", "投信", "自營商", "總買賣超"]
    for i, dt in enumerate(cats):
        try:
            row = [series[n][i] if i < len(series.get(n, [])) else None for n in names]
        except Exception:
            continue
        iso = dt.replace("/", "-")[:10]
        out.append((iso,) + tuple(row))
    return out, cats

def fetch_mi(iso):
    """TWSE 大盤統計: 證券成交金額(億元) + 股總成交量(千股→億股)"""
    u = ("https://www.twse.com.tw/exchangeReport/MI_INDEX?response=json&date=%s&type=ALLBUT0999"
         % iso.replace("-", ""))
    raw = curl(u)
    try:
        d = json.loads(raw)
    except Exception:
        return None
    for t in d.get("tables") or []:
        if "大盤統計" not in t.get("title", ""):
            continue
        amt = vol = None
        for r in t.get("data") or []:
            c0 = str(r[0]).replace(",", "").strip()
            if c0.startswith("證券合計"):
                amt = num(r[1])
                vol = num(r[2])
        if amt is not None:
            return {"amt": amt / 1e8, "vol": vol / 1e8 if vol else None}
    return None

def parse_tpex_table(html):
    """回傳 {code: (fg_net, tr_net, pr_net, total_net)} 股數"""
    out = {}
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", html, re.S):
        cells = [re.sub(r"<[^>]+>", "", c).replace("&nbsp;", "").strip()
                 for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)]
        if len(cells) < 24 or not re.match(r"^[0-9A-Z]{4,5}$", cells[0]):
            continue
        try:
            fg, tr, pr, tt = (num(cells[10]), num(cells[13]), num(cells[22]), num(cells[23]))
        except Exception:
            continue
        if None in (fg, tr, pr, tt):
            continue
        out[cells[0]] = (fg, tr, pr, tt)
    return out

def fetch_tpex(iso):
    """TPEx 三大法人買賣超(個股級). 回傳 (sums, per_stock) 或 (None,None)"""
    s = tpex_session()
    if s is None:
        return None, None
    d = datetime.date.fromisoformat(iso)
    u = ("https://www.tpex.org.tw/web/stock/3insti/daily_trade/3itrade_hedge_result.php"
         "?l=zh-tw&o=htm&se=EW&t=D&d=%s&s=0" % roc_date(d))
    try:
        r = s.get(u)
        if "三大法人" not in r.text:
            return None, None
        ps = parse_tpex_table(r.text)
    except Exception:
        return None, None
    if not ps:
        return None, None
    sums = tuple(sum(v[i] for v in ps.values()) for i in range(4))
    os.makedirs(STOCK_DIR, exist_ok=True)
    with open(os.path.join(STOCK_DIR, iso + ".json"), "w") as fh:
        json.dump(ps, fh)
    return sums, ps

# ---------- 歷史 ----------
def load(p, default):
    try:
        with open(p) as fh:
            return json.load(fh)
    except Exception:
        return default

def save(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(obj, fh, ensure_ascii=False)
    os.replace(tmp, p)

def build_history(mi_cap=12, tpex_cap=12, backfill=True, quiet=False):
    hist = load(HIST_F, {})
    thist = load(TPEX_HIST_F, {})
    iih, _cal = fetch_iih()
    if not iih:
        return hist, thist, None
    for iso, fg, tr, pr, tt in iih:
        hist.setdefault(iso, {})
        hist[iso].update({"fg": fg, "tr": tr, "pr": pr, "tt": tt})
    last_iso = iih[-1][0]
    dates = [x[0] for x in iih]
    if backfill:
        # 由個股快取檔回填 TPEx 匯總（前次中斷可續）
        if os.path.isdir(STOCK_DIR):
            for fn in os.listdir(STOCK_DIR):
                d0 = fn[:-5]
                if d0 not in thist and re.match(r"\d{4}-\d{2}-\d{2}$", d0):
                    try:
                        ps = json.load(open(os.path.join(STOCK_DIR, fn)))
                        sums = [sum(v[i] for v in ps.values()) for i in range(4)]
                        thist[d0] = {"fg": sums[0], "tr": sums[1], "pr": sums[2], "tt": sums[3]}
                    except Exception:
                        pass
        save(TPEX_HIST_F, thist)
        # MI 金額回補（每次上限 mi_cap 筆，逐筆持久化）
        todo = [d0 for d0 in dates if hist.get(d0, {}).get("amt") is None]
        for i0, d0 in enumerate(todo[-mi_cap:]):
            m = fetch_mi(d0)
            if m:
                hist[d0].update(m)
            if i0 % 10 == 9:
                save(HIST_F, hist)
        # TPEx 回補（上限 tpex_cap 筆，由新到舊）
        todo2 = [d0 for d0 in reversed(dates) if d0 not in thist]
        for d0 in todo2[:tpex_cap]:
            sums, _ = fetch_tpex(d0)
            if sums:
                thist[d0] = {"fg": sums[0], "tr": sums[1], "pr": sums[2], "tt": sums[3]}
                save(TPEX_HIST_F, thist)
        save(HIST_F, hist)
        save(TPEX_HIST_F, thist)
    if not quiet:
        print("[歷史] TWSE法人%d筆, 大盤金額%d筆, TPEx法人%d筆 (最新交易日 %s)"
              % (len([1 for v in hist.values() if v.get("fg") is not None]),
                 len([1 for v in hist.values() if v.get("amt") is not None]),
                 len(thist), last_iso))
    return hist, thist, last_iso

# ---------- 統計 ----------
def fmt(v, digits=1):
    return "{:,.{p}f}".format(v, p=digits)

def stat_line(name, series, unit="", scale=1.0, digits=1):
    """series: 依日期升序的數值 list（可能含 None）"""
    pts = [v * scale for v in series if v is not None]
    if len(pts) < 40:
        return "・%s 資料不足(%d筆)" % (name, len(pts))
    cur = pts[-1]
    n = len(pts)
    rng_label = "1年區間" if n >= 120 else "近%d交易市區間" % n
    mean3 = sum(pts[-63:]) / len(pts[-63:])
    ago1 = pts[-22] if n >= 22 else pts[0]
    lo, hi = min(pts), max(pts)
    above = sum(1 for v in pts if v > cur)
    return ("・%s %s%s｜距3月均值 %+.2f｜距1月前 %+.2f｜%s %s~%s｜%d/%d 日高於現值"
            % (name, fmt(cur, digits), unit, cur - mean3, cur - ago1,
               rng_label, fmt(lo, digits), fmt(hi, digits), above, n))

def cum(series, k):
    vals = [v for v in series[-k:] if v is not None]
    return sum(vals) if vals else None

# ---------- 個股 ----------
def stock_flow(code):
    sfile = os.path.join(MACRO, "tw_stock_hist.json")
    shist = load(sfile, {})
    rows = shist.get(code, {})
    thist = load(TPEX_HIST_F, {})
    dates = sorted(thist.keys())
    # 補抓個股(從所有每日快取)
    if os.path.isdir(STOCK_DIR):
        for fn in sorted(os.listdir(STOCK_DIR)):
            d0 = fn[:-5]
            if d0 in rows or not re.match(r"\d{4}-\d{2}-\d{2}$", d0):
                continue
            try:
                ps = json.load(open(os.path.join(STOCK_DIR, fn)))
                if code in ps:
                    rows[d0] = ps[code]
            except Exception:
                pass
    # TWSE 個股來源無官方可抓端點；TPEx 個股來自每日全表快取
    if not rows:
        return None
    ds = sorted(rows.keys())
    def col(i):
        return [rows[d][i] for d in ds]
    out = {"code": code, "dates": ds,
           "fg_shares": col(0), "tr_shares": col(1), "pr_shares": col(2), "tt_shares": col(3)}
    shist[code] = rows
    save(sfile, shist)
    return out

def finmind_stock(code, days=400):
    start = (datetime.date.today() - datetime.timedelta(days=days)).isoformat()
    u = ("https://api.finmindtrade.com/api/v4/data?dataset=TaiwanStockPrice&data_id=%s"
         "&start_date=%s" % (code, start))
    raw = curl(u, 40)
    try:
        d = json.loads(raw)
        rows = [(x.get("date"),
                 num(x.get("Trading_Volume", x.get("volume"))),
                 num(x.get("Trading_money", x.get("trade_amount"))),
                 num(x.get("close_price", x.get("Close_Price"))))
                for x in d["data"] if x.get("date")]
    except Exception:
        return None
    return rows

# ---------- 主輸出 ----------
def main():
    args = sys.argv[1:]
    quiet = "--quiet" in args
    stock = None
    if "--stock" in args:
        stock = args[args.index("--stock") + 1]
    hist, thist, last_iso = build_history(quiet=quiet, backfill=(stock is None))
    lines = []
    out = {"ts": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "items": [], "stock": None}
    if hist and last_iso:
        dates = sorted(d for d, v in hist.items() if v.get("fg") is not None)
        def tw(col):
            return [hist[d].get(col) for d in dates]
        lines.append("【台股大盤｜三大法人買賣超(證交所,億元) 最新交易日 %s】" % last_iso)
        for key, nm in [("fg", "外資及陸資"), ("tr", "投信"), ("pr", "自營商"), ("tt", "三大法人合計")]:
            ser = tw(key)
            lines.append(stat_line(nm + "當日買賣超", ser, " 億元"))
            c5, c20 = cum(ser, 5), cum(ser, 20)
            if c5 is not None and c20 is not None:
                lines.append("　→ 近5日累計 %+.1f 億元、近20日累計 %+.1f 億元" % (c5, c20))
            out["items"].append({"key": key, "name": nm, "cur": ser[-1], "cum5": c5, "cum20": c20,
                                 "line": lines[-2], "cumline": lines[-1]})
        amts = [hist[d].get("amt") for d in dates]
        vols = [hist[d].get("vol") for d in dates]
        if sum(1 for a in amts if a is not None) >= 40:
            lines.append(stat_line("證交所證券成交金額(普通+變更+創新)", amts, " 億元"))
            m3 = [a for a in amts[-63:] if a is not None]
            if m3:
                lines.append("　→ 昨日金額較3月日均值 %+.1f%%" % ((amts[-1] / (sum(m3) / len(m3)) - 1) * 100))
            out["items"].append({"key": "amt", "name": "大盤成交金額", "cur": amts[-1], "line": lines[-1]})
        if sum(1 for v in vols if v is not None) >= 40:
            lines.append(stat_line("證交所證券成交量", vols, " 億股"))
            out["items"].append({"key": "vol", "name": "大盤成交量", "cur": vols[-1], "line": lines[-1]})
        # TPEx 法人（股數→張）
        tdates = sorted(thist.keys())
        if len(tdates) >= 5:
            tser = [thist[d]["tt"] / 1000.0 for d in tdates]
            lines.append("【櫃買中心｜三大法人買賣超(張)】")
            lines.append(stat_line("櫃買三大法人當日合計", tser, " 張", digits=0))
            c5 = cum(tser, 5)
            lines.append("　→ 近5日累計 %+.0f 張（櫃買歷史自 %s 起累積）" % (c5, tdates[0]))
            out["items"].append({"key": "tpex_tt", "name": "櫃買三大法人", "cur": tser[-1],
                                 "line": lines[-1]})
        lines.append("　※ 大盤金額以證交所計；櫃買成交金額官方端點目前無法程式抓取（缺項，未估算）")
    if stock:
        sf = stock_flow(stock)
        fm = finmind_stock(stock)
        lines.append("【個股 %s｜法人與量能】" % stock)
        if sf:
            ds = sf["dates"]
            for key, nm in [("fg_shares", "外資及陸資"), ("tr_shares", "投信"),
                            ("pr_shares", "自營商"), ("tt_shares", "三大法人合計")]:
                ser = [v / 1000.0 for v in sf[key]]
                c5 = cum(ser, 5) or 0
                c20 = cum(ser, 20) or 0
                lines.append("・%s 昨日 %+.0f 張｜近5日 %+.0f 張｜近20日 %+.0f 張（%d個交易日紀錄）"
                             % (nm, ser[-1], c5, c20, len(ds)))
            out["stock"] = {"code": stock, "flow": sf}
        else:
            lines.append("・法人買賣超：無 TPEx 快取紀錄（TWSE 上市個股法人金額目前無官方可抓端點；"
                         "TPEx 上櫃個股需每日累積，或查 https://www.tpex.org.tw 三大法人買賣明細）")
        if fm and len(fm) >= 60:
            vols = [r[1] for r in fm if r[1] is not None]
            amt = [r[2] for r in fm if r[2] is not None]
            cur_v, cur_a = vols[-1], amt[-1]
            m3v = sum(vols[-63:]) / len(vols[-63:])
            m3a = sum(amt[-63:]) / len(amt[-63:])
            lines.append("・成交量 昨日 %s 股｜3月日均 %s 股｜昨/均值 %.2f 倍"
                         % (fmt(cur_v, 0), fmt(m3v, 0), cur_v / m3v))
            lines.append("・成交金額 昨日 %s 億元｜3月日均 %s 億元｜昨/均值 %.2f 倍"
                         % (fmt(cur_a / 1e8, 2), fmt(m3a / 1e8, 2), cur_a / m3a))
    text = "\n".join(lines)
    if not quiet:
        print(text)
    out["text"] = text
    out["last_trade_date"] = last_iso
    save(OUT_F, out)
    return 0

if __name__ == "__main__":
    sys.exit(main())
