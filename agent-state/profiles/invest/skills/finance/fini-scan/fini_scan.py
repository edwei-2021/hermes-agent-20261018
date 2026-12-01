#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fini_scan.py v2 — finicator 綜合壓力循環掃描器
來源策略（每檔至少主+備兩來源）：
  殖利率: Treasury CSV(官方) → FRED CSV(官方鏡像) → Yahoo
  SOFR/EFFR: NY Fed API(官方) → FRED
  VIX/BTC/ETF: Yahoo → FRED
  廣度/恐懼貪婪: CNN(瀏覽器 headers)
綜合壓力＝近252日百分位(最少120) → 四組平均 → 總分；門檻 <55🟢 55-65🟡 65-75🟠 >75🔴
用法: fini_scan.py [--tier fast|full] [--json out.json]
"""
import argparse, csv, io, json, os, re, subprocess, sys, datetime, time, warnings
warnings.filterwarnings("ignore")

DOH = ["--doh-url", "https://1.1.1.1/dns-query"]
HIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "history.jsonl")
Y = datetime.date.today().year

def curl(url, timeout=16, headers=(), tries=1):
    for i in range(tries):
        try:
        # NOTE: try/except below
            args = ["curl", "-sS", "--http1.1"] + DOH + ["-m", str(timeout), "-A", "Mozilla/5.0"]
            for h in headers:
                args += ["-H", h]
            r = subprocess.run(args + [url], capture_output=True, text=True, timeout=timeout + 8)
            if r.returncode == 0 and r.stdout:
                return r.stdout
        except Exception:
            pass
        time.sleep(1.5 * (i + 1))
    return None

def norm(pts):
    out = []
    for d, v in pts:
        try:
            v = float(v) if not isinstance(v, float) else v
        except (TypeError, ValueError):
            continue
        out.append((d, v))
    out.sort()
    return out or None

def treasury_col(rtype, col):
    pts = []
    for yy in (Y - 1, Y):
        t = curl("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=%s&field_tdr_date_value=%d" % (rtype, yy), timeout=20, tries=2)
        if not t:
            continue
        try:
            rows = re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S)
            def cells(r):
                return [c.strip() for c in re.findall(r"<t[hd][^>]*>\s*(?:<[^>]+>\s*)*([^<]*)", r)]
            hdr = cells(rows[0]); idx = None
            for i, c in enumerate(hdr):
                if c.lower().replace(" ", "") in (col.lower().replace(" ", ""), col.lower(), col):
                    idx = i
            if idx is None:
                continue
            for r in rows[1:]:
                cs = cells(r)
                if len(cs) > idx and re.match(r"\d\d/\d\d/\d{4}", cs[0]):
                    try:
                        d = datetime.datetime.strptime(cs[0], "%m/%d/%Y").strftime("%Y-%m-%d")
                        pts.append((d, float(cs[idx])))
                    except ValueError:
                        pass
        except Exception:
            pass
    pts = sorted(set(pts))
    return pts or None

def fred(series):
    t = curl("https://fred.stlouisfed.org/graph/fredgraph.csv?id=" + series, timeout=15, tries=2)
    if not t:
        return None
    pts = []
    for ln in t.splitlines()[1:]:
        parts = ln.split(",")
        if len(parts) >= 2 and parts[-1] and parts[-1] != ".":
            pts.append((parts[0], parts[-1]))
    return norm(pts)

def yahoo(sym, rng="2y"):
    t = curl("https://query1.finance.yahoo.com/v8/finance/chart/%s?range=%s&interval=1d" % (sym, rng), timeout=25)
    if not t:
        return None
    try:
        j = json.loads(t)["chart"]["result"][0]
        ts, cl = j["timestamp"], j["indicators"]["quote"][0]["close"]
        return norm([(datetime.datetime.fromtimestamp(x, datetime.timezone.utc).strftime("%Y-%m-%d"), v)
                     for x, v in zip(ts, cl) if v is not None])
    except Exception:
        return None

def nyfed(market, ref):
    t = curl("https://markets.newyorkfed.org/api/rates/%s/%s/last/500.json" % (market, ref), timeout=15)
    if not t:
        return None
    try:
        j = json.loads(t)
        rows = j.get("rates") or j.get("refRates") or []
        pts = []
        for r in rows:
            if "market_date" in r and r.get(ref):
                d = r["market_date"][0:4] + "-" + r["market_date"][4:6] + "-" + r["market_date"][6:8]
                pts.append((d, float(r[ref])))
            elif "effectiveDate" in r and r.get("percentRate"):
                pts.append((r["effectiveDate"], float(r["percentRate"])))
        return norm(pts)
    except Exception:
        return None

def cnn():
    d0 = (datetime.date.today() - datetime.timedelta(days=400)).isoformat()
    t = curl("https://production.dataviz.cnn.io/index/fearandgreed/graphdata/" + d0, headers=(
        "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Accept: application/json, text/plain, */*", "Origin: https://edition.cnn.com", "Referer: https://edition.cnn.com/"), timeout=20, tries=2)
    if not t:
        return None
    try:
        j = json.loads(t)
        out = {}
        def _ms(p):
            return datetime.datetime.utcfromtimestamp(p["x"] / 1000).date().isoformat()
        hist = j.get("fear_and_greed_historical")
        if hist and hist.get("data"):
            out["fear_and_greed"] = norm([(_ms(p), float(p["y"])) for p in hist["data"]])
        for k, src in (("stock_strength", "stock_price_strength"),
                       ("breadth", "stock_price_breadth"),
                       ("junk_bond_demand", "junk_bond_demand")):
            v = j.get(src)
            if v and v.get("data"):
                out[k] = norm([(_ms(p), float(p["y"])) for p in v["data"]])
        return out or None
    except Exception:
        return None

def chain(*fns):
    for f in fns:
        try:
            v = f()
        except Exception:
            v = None
        if v:
            return v
    return None

def pctile(pts, win=252, minwin=120):
    if not pts or len(pts) < minwin:
        return None
    w = [v for _, v in pts[-win:]]
    last = w[-1]
    return 100.0 * sum(1 for v in w if v <= last) / len(w)

def dd_series(pts, win=252):
    if not pts:
        return None
    w = pts[-win:]
    out, hi = [], w[0][1]
    for d, v in w:
        hi = max(hi, v)
        out.append((d, (v / hi - 1) * 100.0))
    return out

def chg(pts, n):
    if not pts or len(pts) <= n:
        return None
    return (pts[-1][1] / pts[-(n + 1)][1] - 1.0) * 100

def rel3m(a, b):
    ca, cb = chg(a, 63), chg(b, 63)
    return None if ca is None or cb is None else ca - cb

LV = {0: "🟢", 1: "🟡", 2: "🟠", 3: "🔴"}

def build():
    raw = {}
    raw["spx"] = yahoo("^GSPC")
    raw["us10y"] = chain(lambda: treasury_col("daily_treasury_yield_curve", "10 Yr"), lambda: fred("DGS10"), lambda: yahoo("^TNX"))
    raw["us30y"] = chain(lambda: treasury_col("daily_treasury_yield_curve", "30 Yr"), lambda: fred("DGS30"))
    raw["real10"] = chain(lambda: treasury_col("daily_treasury_real_yield_curve", "10 Yr"), lambda: fred("DFII10"))
    raw["vix"] = chain(lambda: yahoo("^VIX"), lambda: fred("VIXCLS"))
    raw["dxy"] = chain(lambda: fred("DTWEXBGS"), lambda: yahoo("DX-Y.NYB"))
    raw["ew"] = yahoo("RSP")
    raw["hyg"] = yahoo("HYG")
    raw["lqd"] = yahoo("LQD")
    raw["sofr"] = chain(lambda: nyfed("secured", "sofr"), lambda: fred("SOFR"))
    raw["effr"] = chain(lambda: nyfed("unsecured", "effr"), lambda: fred("EFFR"))
    raw["btc"] = chain(lambda: yahoo("BTC-USD"), lambda: fred("BTCUSD"))
    raw["cnn"] = cnn()
    raw["ipo"] = yahoo("IPO")
    raw["ai"] = [(s, yahoo(s)) for s in ("ORCL", "CRWV")]
    if raw["sofr"] and raw["effr"]:
        e = dict(raw["effr"])
        raw["sofr_sp"] = [(d, v - e[d]) for d, v in raw["sofr"] if d in e] or None
    return raw

GROUPS = {"利率壓力": ["us10y", "real10", "us30y", "dxy"],
          "股市內部壓力": ["vix", "nhnl", "mccl", "ewr", "spxdd"],
          "信用壓力": ["hygdd", "lqddd", "junk", "hyglqd"],
          "流動性與投機": ["sofr", "btcdd", "ai", "ipo"]}

def comp(raw):
    C = {}
    def P(pts, d):
        p = pctile(pts)
        return None if p is None else (p if d > 0 else 100 - p)
    C["us10y"] = P(raw.get("us10y"), 1); C["real10"] = P(raw.get("real10"), 1)
    C["us30y"] = P(raw.get("us30y"), 1); C["dxy"] = P(raw.get("dxy"), 1)
    C["vix"] = P(raw.get("vix"), 1)
    c = raw.get("cnn") or {}
    C["nhnl"] = P(c.get("stock_strength"), -1)
    C["mccl"] = P(c.get("breadth"), -1)
    C["junk"] = P(c.get("junk_bond_demand"), 1)
    if raw.get("ew") and raw.get("spx"):
        e = dict(raw["ew"]); s = dict(raw["spx"])
        C["ewr"] = None if not [(x) for x in e if x in s] else 100 - pctile([(d, e[d] / s[d]) for d in sorted(set(e) & set(s))])
    if raw.get("spx"):
        C["spxdd"] = None if dd_series(raw["spx"]) is None else pctile(dd_series(raw["spx"]))
        C["spx_dd_now"] = None if not raw["spx"] else raw["spx"][-1][1] / max(v for _, v in raw["spx"][-252:]) * 100 - 100
    if raw.get("hyg"):
        C["hygdd"] = pctile(dd_series(raw["hyg"]))
    if raw.get("lqd"):
        C["lqddd"] = pctile(dd_series(raw["lqd"]))
    if raw.get("hyg") and raw.get("lqd"):
        h = dict(raw["hyg"]); l = dict(raw["lqd"])
        C["hyglqd"] = None if not set(h) & set(l) else 100 - pctile([(d, h[d] / l[d]) for d in sorted(set(h) & set(l))])
    C["sofr"] = P(raw.get("sofr_sp"), 1)
    C["btcdd"] = None if dd_series(raw.get("btc"), 365) is None else pctile(dd_series(raw["btc"], 365))
    if raw.get("spx"):
        rels = [rel3m(p, raw["spx"]) for _, p in raw.get("ai", []) if p]
        C["ai_raw"] = None if not rels else sum(rels) / len(rels)
        C["ai"] = None if C["ai_raw"] is None else max(0.0, min(100.0, 50 - C["ai_raw"] * 1.67))
    C["ipo_raw"] = rel3m(raw.get("ipo"), raw.get("spx")) if raw.get("ipo") else None
    C["ipo"] = None if C["ipo_raw"] is None else max(0.0, min(100.0, 50 - C["ipo_raw"] * 1.67))
    gv = {}
    for g, ks in GROUPS.items():
        vs = [C[k] for k in ks if isinstance(C.get(k), float)]
        gv[g] = sum(vs) / len(vs) if vs else None
    ok = [v for v in gv.values() if v is not None]
    return (sum(ok) / len(ok) if len(ok) >= 2 else None), gv, C

def obnd(v):
    return None if v is None else (0 if v < 55 else 1 if v < 65 else 2 if v < 75 else 3)

def band(v, bands):
    if v is None:
        return None
    for lo, hi, lvl in bands:
        if lo < v <= hi:
            return lvl
    return 3

def gdesc(g, v):
    if v is None:
        return "資料暫時失聯"
    if g == "利率壓力":
        return ("利率處於近一年低檔，是股市估值的後盾" if v < 30 else
                "利率適中，環境中性" if v < 55 else
                "利率正逼近一年高位，壓抑估值" if v < 70 else
                "利率直逼一年極限，成長股與現金流資產明顯承壓" if v < 85 else
                "利率在一年極端區，是目前最大的風險來源")
    if g == "股市內部壓力":
        return ("股市內部健康：漲勢普及、沒有恐慌跡象" if v < 40 else
                "內部中性：漲跌互見" if v < 55 else
                "內部轉弱：指數靠權值撐盤，上漲家數在縮減" if v < 70 else
                "內部明顯惡化：跌勢開始普及" if v < 85 else
                "恐慌性廣跌")
    if g == "信用壓力":
        return ("信用市場平穩，利差無惡化跡象" if v < 40 else
                "信用面大致平穩，些微摩擦" if v < 60 else
                "垃圾債需求轉弱，留意信用利差擴散" if v < 75 else
                "信用壓力升高——這是歷來大跌的典型前兆")
    if g == "流動性與投機":
        return ("資金寬裕，投機資金活躍" if v < 40 else
                "資金面中性" if v < 55 else
                "投機資金退潮（AI、加密相關降溫）" if v < 75 else
                "資金收緊且投機資金出走")
    return None

def stance(overall, gv, combo_n):
    if overall is None:
        return None, "資料不足，無法給出倉位建議"
    idx = 0 if overall < 45 else 1 if overall < 55 else 2 if overall < 65 else 3 if overall < 75 else 4
    notes = []
    if combo_n == 3:
        idx = min(4, idx + 1)
        notes.append("預警組合三條件全數成立")
    cr = gv.get("信用壓力")
    if isinstance(cr, float) and cr >= 70:
        idx = min(4, idx + 1)
        notes.append("信用面轉弱")
    names = ["積極建倉", "分批布局", "持有觀望", "減碼防守", "出脫避險"]
    reasons = [
        "四個面向幾乎都沒有壓力，環境對持股友好，回檔可加碼",
        "整體壓力溫和，可分批布局，但避開利率敏感與高估值標的",
        "局部壓力升高但沒有系統性訊號，維持現有部位、不追高也不恐慌減碼",
        "多個面向轉弱，建議下調淨曝險、提高現金比重",
        "壓力面全面告急或預警成立，以保留資本為最優先"]
    rate, breadth, credit = gv.get("利率壓力"), gv.get("股市內部壓力"), gv.get("信用壓力")
    if all(isinstance(x, float) for x in (rate, breadth, credit)) and rate >= 85 and breadth < 40 and credit < 40:
        notes.append("壓力集中在利率面、信用與廣度都健康，屬結構性而非系統性風險：核心持股可留，優先砍利率敏感與高估值部位")
    r = reasons[idx] if not notes else reasons[idx] + "；" + "；".join(notes)
    return names[idx], r

def stat_line(name, pts, d=2, unit="", scale=1.0):
    if not pts or len(pts) < 60:
        return "・%s：資料不足" % name
    cur = pts[-1][1] * scale
    w = pts[-252:]
    hi = max(v for _, v in w) * scale
    lo = min(v for _, v in w) * scale
    a3 = sum(v for _, v in pts[-63:]) / len(pts[-63:]) * scale
    m1 = pts[-22][1] * scale if len(pts) >= 22 else None
    higher = sum(1 for _, v in w if v > pts[-1][1])
    f = "%." + str(d) + "f"
    s = "・%s %s%s｜距3月均值 %+.2f" % (name, f % cur, unit, cur - a3)
    if m1 is not None:
        s += "｜距1月前 %+.2f" % (cur - m1)
    s += "｜1年區間 %s~%s｜近一年 %d/%d 日高於現值" % (f % lo, f % hi, higher, len(w))
    return s


USAGE = {
    "美國10Y殖利率": "股票估值的折現率基準，越高越壓抑高估值與成長股",
    "美國30Y殖利率": "長期資金成本，創新高壓抑房貸、基建與长久期資產",
    "10Y實質利率(TIPS)": "對估值與黃金最直接的压力，亦是作者預警組合條件之一(≥2.5%)",
    "VIX": "選擇權市場隱含的30天波動預期；升=避險/恐慌需求上升；作者門檻20黃/25橙/30紅",
    "美元指數(貿易加權)": "美元轉強壓抑新興市場、原物料與美股外商營收",
    "比特幣": "投機資金風險偏好溫度計，常領先股市高β板塊",
    "SOFR−EFFR利差": "回購市場資金壓力計；作者門檻：≥0bp=略微緊、<-30bp=寬裕",
    "CNN恐懼貪婪指數": "混合七項情緒指標；≤25極度恐慌、≥75極度貪婪",
    "CNN股價強度(淨新高−淨新低)": "廣度計(0以上=上漲動能勝過下跌)；轉負代表跌勢普及",
    "McClellan震盪指標": "CNN廣度指標(上漲家數McClellan指數)；指數下滑=廣度惡化，上升=改善",
    "垃圾債認購倍率": "垃圾債標售認購/發行倍數；需求萎縮=信用事件前兆（CNN指數，一年振幅極小，看方向即可）",
}
def pos_word(higher, n):
    f = higher / float(n) if n else 0.5
    return ("接近一年高點(%d/%d日更高)" % (higher, n) if f <= 0.05 else
            "處於一年區間上段" if f <= 0.34 else
            "處於一年區間中段" if f <= 0.66 else
            "處於一年區間下段" if f <= 0.95 else
            "接近一年低點(%d/%d日更高)" % (higher, n))
def auth_zone(name, v):
    if v is None:
        return None
    z = {"美國10Y殖利率": ((4.5, "綠(溫和)"), (5.0, "黃(適中)"), (5.25, "橙(偏高)"), (99, "紅(壓制)")),
         "10Y實質利率(TIPS)": ((1.5, "綠"), (2.0, "黃"), (2.5, "橙"), (99, "紅")),
         "VIX": ((20, "綠(平靜)"), (25, "黃(抬升)"), (30, "橙(警戒)"), (999, "紅(極度恐慌)")),
         "SOFR−EFFR利差": ((-30, "綠(寬裕)"), (0, "黃"), (1e9, "橙(緊)")),
         "CNN恐懼貪婪指數": ((25, "極度恐慌"), (45, "恐慌"), (55, "中性"), (75, "貪婪"), (999, "極度貪婪"))}
    if name not in z:
        return None
    for ub, lab in z[name]:
        if v < ub:
            return lab
    return None
def mom_word(d, lo, hi):
    rng = max(hi - lo, 1e-9)
    return "與上月大致持平" if abs(d) < 0.05 * rng else ("較上月上升" if d > 0 else "較上月下降")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier", default="full", choices=["fast", "full"])
    ap.add_argument("--json", default=None)
    args = ap.parse_args()
    raw = build()
    overall, gv, C = comp(raw)
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M 台北")
    cnn = raw.get("cnn") or {}
    L = ["【Finicator 客觀數據掃描】%s" % ts]
    def add_stat(nm, pts, dd, uu, scale=1.0, sect="g-rate"):
        L.append(stat_line(nm, pts, dd, uu, scale))
        cur = pts[-1][1] * scale
        w = pts[-252:]
        hi = max(v for _, v in w) * scale
        lo = min(v for _, v in w) * scale
        m1 = pts[-22][1] * scale if len(pts) >= 22 else cur
        a3 = sum(v for _, v in w[-63:]) / float(len(w[-63:])) * scale
        higher = sum(1 for _, v in w if v > pts[-1][1])
        z = auth_zone(nm, pts[-1][1] * scale)
        parts = []
        if nm in USAGE:
            parts.append("用途：" + USAGE[nm])
        sig = []
        if z:
            sig.append("作者分區=%s" % z)
        sig.append(pos_word(higher, len(w)))
        sig.append(mom_word(cur - m1, lo, hi))
        L.append("  → 意義：" + "、".join(sig))
        zc = None
        if z:
            zc = [z, {"綠": "b-green", "黃": "b-yellow", "橙": "b-orange", "紅": "b-red", "極": "b-red"}.get(z[0], "b-gray")]
        PAGE.append({"sect": sect, "name": nm, "val": ("%." + str(dd) + "f") % cur + (" " + uu if uu else ""),
                     "zone": zc, "d3": "%+.2f" % (cur - a3), "d1": "%+.2f" % (cur - m1),
                     "lo": round(lo, 2), "hi": round(hi, 2), "cur": round(cur, 2),
                     "above": "%d/%d 日高於現值" % (higher, len(w)),
                     "mean": "、".join(sig), "usage": USAGE.get(nm, ""),
                     "dir": "+" if cur - m1 > 0.005 * max(hi - lo, 1e-9) else ("-" if cur - m1 < -0.005 * max(hi - lo, 1e-9) else "0")})
        return cur
    PAGE = []
    for nm, key, dd, uu, sect in (("美國10Y殖利率", "us10y", 2, "%", "g-rate"), ("美國30Y殖利率", "us30y", 2, "%", "g-rate"),
                            ("10Y實質利率(TIPS)", "real10", 2, "%", "g-rate"), ("VIX", "vix", 1, "", "g-senti"),
                            ("美元指數(貿易加權)", "dxy", 2, "", "g-rate"), ("比特幣", "btc", 0, " USD", "g-spec")):
        if raw.get(key):
            add_stat(nm, raw[key], dd, uu, sect=sect)
    if raw.get("sofr_sp"):
        add_stat("SOFR−EFFR利差", raw["sofr_sp"], 1, "bp", scale=100.0, sect="g-rate")
    if cnn.get("fear_and_greed"):
        add_stat("CNN恐懼貪婪指數", cnn["fear_and_greed"], 0, "", sect="g-senti")
    if cnn.get("stock_strength"):
        add_stat("CNN股價強度(淨新高−淨新低)", cnn["stock_strength"], 1, "", sect="g-senti")
    if cnn.get("breadth"):
        add_stat("McClellan震盪指標", cnn["breadth"], 0, "", sect="g-senti")
    if cnn.get("junk_bond_demand"):
        add_stat("垃圾債認購倍率", cnn["junk_bond_demand"], 2, "x", sect="g-credit")
    sp = raw.get("spx") or []
    spx_ma50 = spx_dd = None
    if len(sp) >= 252:
        cur = sp[-1][1]
        spx_ma50 = sum(v for _, v in sp[-50:]) / 50.0
        w = sp[-252:]
        hi = max(v for _, v in w)
        lo = min(v for _, v in w)
        ytd = next((v for dt, v in sp if dt.startswith(ts[:4])), None)
        up = sum(1 for _, v in w if v > cur)
        spx_dd = (cur / hi - 1) * 100
        s = "・S&P500 %d｜距50日均線 %+.1f%%｜距252日高點 %+.1f%%｜1年區間 %d~%d｜近一年 %d/%d 日收盤高於現值" % (cur, (cur / spx_ma50 - 1) * 100, spx_dd, lo, hi, up, len(w))
        if ytd:
            s += "｜年初至今 %+.1f%%" % ((cur / ytd - 1) * 100)
        L.append(s)
        sig = ["收盤%s50日均線" % ("低於" if cur < spx_ma50 else "高於"),
               "距高%s%%（通識：-5~-10%%=回檔，>-10%%=修正）" % ("%.1f" % spx_dd),
               "作者預警組合條件A門檻為距高≥-3%%，目前%s" % ("接近" if spx_dd >= -5 else "未接近")]
        L.append("  → 意義：" + "、".join(sig))
        PAGE.append({"sect": "g-credit", "name": "S&P 500", "val": "{:,}".format(int(cur)), "zone": None,
                     "special": ["距50日均線 %+.1f%%" % ((cur / spx_ma50 - 1) * 100), "距252日高點 %+.1f%%（回檔區=通識-5~-10%%）" % spx_dd,
                                 ("年初至今 %+.1f%%" % ((cur / ytd - 1) * 100)) if ytd else None, "1年區間 %d ~ %d" % (lo, hi)],
                     "lo": lo, "hi": hi, "cur": cur, "above": "%d/%d 日收盤高於現值" % (up, len(w)),
                     "mean": "、".join(sig), "usage": "大盤位置；距高門檻為作者預警組合條件A", "dir": "-" if cur < spx_ma50 else "+"})
    def _dd(pts):
        if not pts or len(pts) < 60:
            return None
        return (pts[-1][1] / max(v for _, v in pts[-252:]) - 1) * 100
    ddh, ddl = _dd(raw.get("hyg")), _dd(raw.get("lqd"))
    hyglqd_gap = None
    if ddh is not None and ddl is not None:
        hyglqd_gap = ddh - ddl
        L.append("・HYG(垃圾債ETF)距52週高點 %+.2f%%｜LQD(投資級ETF)距52週高點 %+.2f%%｜兩者差距 %+.2f 個百分點" % (ddh, ddl, hyglqd_gap))
        L.append("  → 用途：垃圾債若比投資級弱=利差擴散、避險前兆｜意義：%s" % ("HYG跌幅較小，信用利差未擴散" if hyglqd_gap >= 0 else "HYG跌幅較大，信用利差正在擴散 ⚠️"))
        PAGE.append({"sect": "g-credit", "name": "HYG − LQD 距52週高點差距", "val": "%+.2f pp" % hyglqd_gap,
                     "zone": ["信用未擴散", "b-green"] if hyglqd_gap >= 0 else ["利差擴散", "b-red"],
                     "special": ["HYG 距52週高 %+.2f%%" % ddh, "LQD 距52週高 %+.2f%%" % ddl],
                     "mean": "垃圾債%s投資級 → 信用利差%s" % ("跌幅小於" if hyglqd_gap >= 0 else "跌幅大於", "未擴散" if hyglqd_gap >= 0 else "正在擴散"),
                     "usage": "垃圾債若比投資級弱=利差擴散、避險前兆", "dir": "0"})
    ratio3m = None
    if raw.get("ew") and sp:
        e = dict(raw["ew"])
        s2 = dict(sp)
        ratio = [(d, e[d] / s2[d]) for d in sorted(set(e) & set(s2))]
        if len(ratio) >= 63:
            cur = ratio[-1][1]
            ratio3m = (cur / ratio[-63][1] - 1) * 100
            s = "・等權/市值加權(RSP÷SPX) %.4f｜近3月 %+.1f%%" % (cur, ratio3m)
            if len(ratio) >= 252:
                s += "｜近1年 %+.1f%%" % ((cur / ratio[-252][1] - 1) * 100)
            L.append(s)
            L.append("  → 用途：比值上升=漲勢普及、結構健康｜意義：%s" % ("近3月等權跑贏，廣度擴張中" if ratio3m >= 0 else "近3月等權跑輸，漲勢集中於權值"))
            sp1y = ("近1年 %+.1f%%" % ((cur / ratio[-252][1] - 1) * 100)) if len(ratio) >= 252 else None
            PAGE.append({"sect": "g-credit", "name": "等權/市值加權 (RSP÷SPX)", "val": "%.4f" % cur, "zone": None,
                         "special": [x for x in ["近3月 %+.1f%%" % ratio3m, sp1y] if x],
                         "mean": "近3月等權%s" % ("跑贏、廣度擴張中" if ratio3m >= 0 else "跑輸、漲勢集中權值"),
                         "usage": "比值上升=漲勢普及、結構健康", "dir": "+" if ratio3m >= 0 else "-"})
    if C.get("ai_raw") is not None:
        L.append("・AI融資籃子(ORCL,CRWV)近3月報酬 − SPX近3月報酬 = %+.0f 個百分點" % C["ai_raw"])
        L.append("  → 用途：作者自訂的AI融資相關資金代理｜意義：%s%.0f個百分點" % ("資金退潮，落後大盤" if C["ai_raw"] < 0 else "資金回流，跑贏大盤", abs(C["ai_raw"])))
        PAGE.append({"sect": "g-spec", "name": "AI融資籃子(ORCL,CRWV) 近3月相對SPX", "val": "%+.0f pp" % C["ai_raw"],
                     "zone": ["資金退潮", "b-red"] if C["ai_raw"] < 0 else ["資金回流", "b-green"],
                     "special": ["近3月報酬%s大盤 %.0f 個百分點" % ("落後" if C["ai_raw"] < 0 else "跑贏", abs(C["ai_raw"]))],
                     "mean": "AI 融資相關資金%s" % ("持續撤離" if C["ai_raw"] < 0 else "回流"), "usage": "作者自訂的 AI 融資相關資金代理", "dir": "-" if C["ai_raw"] < 0 else "+"})
    if C.get("ipo_raw") is not None:
        L.append("・新股ETF(IPO)近3月報酬 − SPX近3月報酬 = %+.0f 個百分點" % C["ipo_raw"])
        L.append("  → 用途：新股/新經濟募資需求 proxy｜意義：%s" % ("風險偏好轉弱" if C["ipo_raw"] < 0 else "風險偏好回升"))
        PAGE.append({"sect": "g-spec", "name": "新股ETF(IPO) 近3月相對SPX", "val": "%+.0f pp" % C["ipo_raw"],
                     "zone": ["風險偏好轉弱", "b-orange"] if C["ipo_raw"] < 0 else ["風險偏好回升", "b-green"],
                     "special": ["近3月報酬%s大盤 %.0f 個百分點" % ("落後" if C["ipo_raw"] < 0 else "跑贏", abs(C["ipo_raw"]))],
                     "mean": "新股/新經濟募資需求%s" % ("轉弱" if C["ipo_raw"] < 0 else "回升"), "usage": "新股募資需求 proxy", "dir": "-" if C["ipo_raw"] < 0 else "+"})
    # ---- 台股大盤資金流向（官方 TWSE/TPEx，tw_market_flow.py 產製） ----
    tw_tt20 = None
    try:
        subprocess.run([sys.executable, os.path.expanduser(
            "~/.hermes/profiles/invest/skills/finance/tw-market-flow/tw_market_flow.py"),
            "--quiet"], timeout=280, capture_output=True)
    except Exception:
        pass
    try:
        tf = json.load(open(os.path.expanduser("~/.hermes/profiles/invest/macro/tw_flow.json"), encoding="utf-8"))
        if tf.get("text"):
            L.append("")
            L.append(tf["text"])
        UNIT_TW = {"fg": " 億元", "tr": " 億元", "pr": " 億元", "tt": " 億元",
                   "amt": " 億元", "vol": " 億股", "tpex_tt": " 張"}
        USAGE_TW = {"fg": "外資是台股最大買賣力量，連續大額買賣超常領先或同步行情方向；需與成交量輪證",
                    "tr": "投信(本土法人)常與外資反向，連續買超較常出現在跌勢中段或底檔整理",
                    "pr": "自營商部位最短，買賣超反映當沖/避險需求，趨勢意義最低",
                    "tt": "三大法人合計=法人進出全貌；近20日累計比單日更能排除噪音",
                    "amt": "成交金額=市場換手資金；量價同升價漲，量縮價跌屬買氣萎縮",
                    "vol": "成交量與金額互為驗證，單位億股",
                    "tpex_tt": "櫃買三大法人買賣超(張)；散熱/AI鏈多在上櫃(如雙鴻3324)，需與個股併看"}
        for it in tf.get("items", []):
            val = it.get("cur")
            vs = "—"
            if isinstance(val, (int, float)):
                vs = ("{:+,.0f}" if it.get("key") == "tpex_tt" else "{:+,.1f}" if it.get("key") in ("fg", "tr", "pr", "tt") else "{:,.1f}").format(val)
            PAGE.append({"sect": "g-tw", "name": it.get("name", "") + "｜" + str(tf.get("last_trade_date", "")),
                         "val": vs + UNIT_TW.get(it.get("key", ""), ""), "zone": None,
                         "special": [s for s in (it.get("line", ""), it.get("cumline") or "") if s],
                         "mean": it.get("cumline") or "",
                         "usage": USAGE_TW.get(it.get("key", ""), ""),
                         "dir": ("+" if val > 0 else "-") if isinstance(val, (int, float)) else ""})
        for it in tf.get("items", []):
            if it.get("key") == "tt":
                tw_tt20 = it.get("cum20")
        if not tf.get("items"):
            L.append("(台股資金流向：tw_flow.json 尚無資料，tw_market_flow.py 待首轮回補完成)")
    except Exception:
        pass
    a = spx_dd is not None and spx_dd >= -3
    b = bool(cnn.get("stock_strength")) and cnn["stock_strength"][-1][1] < 0
    rv = raw["real10"][-1][1] if raw.get("real10") else None
    c = rv is not None and rv >= 2.5
    n = sum(1 for x in (a, b, c) if x)
    def yn(x):
        return "成立" if x else "未成立"
    L.append("預警組合(作者門檻，需三條件同時成立)：A SPX距252日高點 %s%%(門檻≥-3%%)→%s｜B 淨新高 %s家(門檻<0)→%s｜C 實質10Y %s%%(門檻≥2.5%%)→%s ⇒ %d/3"
             % (("—" if spx_dd is None else "%.1f" % spx_dd), yn(a),
                ("—" if not cnn.get("stock_strength") else "%+.0f" % cnn["stock_strength"][-1][1]), yn(b),
                ("—" if rv is None else "%.2f" % rv), yn(c), n))
    # ---- 規則化投資建議（規則明細，可審計） ----
    vix_v = raw["vix"][-1][1] if raw.get("vix") else None
    btc_pos_low = bool(raw.get("btc")) and sum(1 for _, v in raw["btc"][-252:] if v > raw["btc"][-1][1]) >= 0.95 * min(len(raw["btc"]), 252)
    bear = []
    bull = []
    if c:
        bear.append("實質10Y %.2f%%≥作者紅線2.5%%：估值面壓制" % rv)
    if vix_v is not None and vix_v >= 30:
        bull.append("VIX %.0f 達作者紅區(極度恐慌)：通識上恐慌極端多出現在回檔低檔區，反向者自此區間分批留意買點" % vix_v)
    if hyglqd_gap is not None and hyglqd_gap >= 0:
        bull.append("信用利差未擴散(HYG跌幅小於LQD %.1f 個百分點)" % hyglqd_gap)
    if ratio3m is not None and ratio3m >= 0:
        bull.append("廣度擴張(等權近3月 %+.1f%%)" % ratio3m)
    if btc_pos_low:
        bear.append("比特幣近一年低檔：投機資金風險偏好全年最低區")
    if C.get("ai_raw") is not None and C["ai_raw"] < -15:
        bear.append("AI融資概念3月相對落後 %.0f 個百分點：該題材持續殺估值中" % abs(C["ai_raw"]))
    if tw_tt20 is not None and tw_tt20 <= -100:
        bear.append("台股法人近20日合計淨賣超 %.0f 億元(門檻±100億，助理自訂)：法人持續撤離" % abs(tw_tt20))
    if tw_tt20 is not None and tw_tt20 >= 100:
        bull.append("台股法人近20日合計淨買超 %.0f 億元(門檻±100億，助理自訂)：法人資金回補" % tw_tt20)
    miss2 = []
    for nm2, k2 in (("10Y/30Y", "us10y"), ("實質10Y", "real10"), ("VIX", "vix"), ("美元", "dxy"), ("SPX", "spx"),
                    ("SOFR/EFFR", "sofr_sp"), ("BTC", "btc"), ("HYG/LQD", "hyg"), ("RSP", "ew"), ("IPO", "ipo")):
        if not raw.get(k2):
            miss2.append(nm2)
    for nm2, k2 in (("恐懼貪婪", "fear_and_greed"), ("淨新高", "stock_strength"), ("McClellan", "breadth"), ("垃圾債需求", "junk_bond_demand")):
        if not cnn.get(k2):
            miss2.append(nm2)
    if miss2:
        L.append("暫時失聯來源: " + "、".join(miss2) + "（相關『意義/建議』未納入本輪，下次掃描自動補抓）")
    L.append("")
    L.append("【投資建議(規則化推導，非保證)】")
    L.append("偏空事實：" + ("；".join(bear) if bear else "無"))
    L.append("偏多事實：" + ("；".join(bull) if bull else "無"))
    credit_worse = hyglqd_gap is not None and hyglqd_gap < -2
    vix_panic = vix_v is not None and vix_v >= 30
    if n == 3 or credit_worse:
        adv = "減碼防守：預警組合三條件成立或信用利差明顯擴散時，依規則降低股票淨曝險、提高現金與短天期債券"
    elif c and vix_panic:
        adv = ("中性偏保守＋分批撿回檔：實質利率紅區使『全倉衝進』不符合規則，但恐慌極端且信用/廣度健康，"
               "依規則可對具現金流的低估值標的分批加碼(每批不超過預定倉位的1/3)，回避高估值AI概念與长久期資產(REITs/長債)；"
               "若 VIX 續升破 35 或預警組合升至 3/3，改為減碼")
    elif c:
        adv = "降低β：實質利率紅區但市場未恐慌，規則建議避開利率敏感與高估值板塊，不新增股票曝險"
    elif vix_panic:
        adv = "積極分批：利率非紅區且出現恐慌極端、信用健康，規則上屬歷史上較佳的買進環境"
    else:
        adv = "中性：維持目標配置，不特別加碼或減碼"
    L.append("結論：" + adv)
    L.append("依據：門檻與預警組合取自您上傳的 finicator16.html 作者常數；推導規則寫死在 fini_scan.py 可逐行審查；標『通識』者為市場慣例說法。屬參考，非投資建議。")
    L.append("資料來源: home.treasury.gov、markets.newyorkfed.org、Yahoo Finance、production.dataviz.cnn.io、twse.com.tw(IIH2/MI_INDEX)、tpex.org.tw(三大法人明細)、FinMind（全部公開可查核）")
    # ---- 動態網頁資料（macro/macro_data.js，供 macro_report.html 開檔時載入最新值） ----
    try:
        mac = {"ts": ts,
               "sections": [("g-rate", "利率與資金面"), ("g-senti", "市場情緒與廣度"), ("g-credit", "信用與股市結構"), ("g-spec", "投機與新經濟資金"), ("g-tw", "台股大盤資金流向(官方TWSE/TPEx)")],
               "cards": PAGE,
               "combo": {"a": bool(a), "b": bool(b), "c": bool(c), "n": n,
                         "sa": "S&P500 距 252 日高點 %s%%（門檻：距高 ≥ -3%%）" % ("—" if spx_dd is None else "%.1f" % spx_dd),
                         "sb": "CNN 股價強度 %s（門檻：< 0）" % ("—" if not cnn.get("stock_strength") else "%.1f" % cnn["stock_strength"][-1][1]),
                         "sc": "10Y 實質利率 %s%%（門檻：≥ 2.5%%）" % ("—" if rv is None else "%.2f" % rv)},
               "advice": {"bear": bear, "bull": bull, "concl": adv},
               "missing": miss2}
        mdir = os.path.expanduser("~/.hermes/profiles/invest/macro")
        os.makedirs(mdir, exist_ok=True)
        with open(os.path.join(mdir, "macro_data.js"), "w", encoding="utf-8") as f:
            f.write("window.MACRO = " + json.dumps(mac, ensure_ascii=False) + ";")
    except Exception:
        pass
    rec = {"ts": ts, "tier": args.tier, "overall": overall, "groups": gv,
           "C": {k: round(v, 2) for k, v in C.items() if isinstance(v, float)}, "combo": [a, b, c]}
    print("\n".join(L))
    with open(HIST, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(rec, f, ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
