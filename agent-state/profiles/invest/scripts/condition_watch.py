#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""盤中/盤後條件式信號監看（規則比對，非判斷；門檻見 scripts/conditions.json）。
- intraday 模式（09:00-13:35）：價、量條件用 Yahoo 盤中資料
- postclose 模式（17:45-20:00）：收盤價 + TPEx 個股外資當日買賣超（tw_market_flow）
- 每個條件每日只告警一次（macro/condition_seen.json 去重）
- 有觸發才輸出（stdout 非空 = cron 推播）
"""
import json, os, re, subprocess, sys, datetime, urllib.request

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COND = os.path.join(BASE, "scripts", "conditions.json")
SEEN = os.path.join(BASE, "macro", "condition_seen.json")
TZ = datetime.timezone(datetime.timedelta(hours=8))

def now(): return datetime.datetime.now(TZ)

def yahoo(sym, rng, interval):
    url = "https://query1.finance.yahoo.com/v8/finance/chart/%s?range=%s&interval=%s" % (sym, rng, interval)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.load(r)["chart"]["result"][0]

def ysym(c):
    return c["symbol"] + (".TWO" if c.get("board") == "two" else ".TW")

def intraday_quote(c, cache={}):
    k = c["symbol"]
    if k in cache: return cache[k]
    r = yahoo(ysym(c), "1d", "5m")
    q = r["indicators"]["quote"][0]
    closes = [x for x in (q.get("close") or []) if x is not None]
    vols = [x for x in (q.get("volume") or []) if x is not None]
    price = closes[-1] if closes else (r.get("meta") or {}).get("regularMarketPrice")
    cum_vol = sum(vols) if vols else None
    cache[k] = (price, cum_vol)
    return cache[k]

def avg20_vol(c, cache={}):
    k = c["symbol"]
    if k in cache: return cache[k]
    r = yahoo(ysym(c), "1mo", "1d")
    q = r["indicators"]["quote"][0]
    bars = [(ts, v) for ts, v in zip(r["timestamp"], q["volume"]) if v]
    today = now().strftime("%Y-%m-%d")
    hist = [v for ts, v in bars if datetime.datetime.fromtimestamp(ts, TZ).strftime("%Y-%m-%d") != today]
    a = sum(hist[-20:]) / max(len(hist[-20:]), 1) if hist else None
    cache[k] = a
    return cache[k]

def last_close(c):
    r = yahoo(ysym(c), "5d", "1d")
    q = r["indicators"]["quote"][0]
    closes = [x for x in q["close"] if x is not None]
    return closes[-1] if closes else None

def vol_pace(c):
    t = now()
    start = t.replace(hour=9, minute=0, second=0, microsecond=0)
    end = t.replace(hour=13, minute=30, second=0, microsecond=0)
    el = (t - start).total_seconds() / (end - start).total_seconds()
    el = min(max(el, 0.0), 1.0)
    if el < 0.15: return None  # 開盤頭 40 分鐘樣本不足
    price, cum = intraday_quote(c)
    a = avg20_vol(c)
    if cum is None or not a: return None
    return (cum / max(el, 0.15)) / a

FG_CACHE = {}
def foreign_today_shares(c):
    """TPEx 個股當日外資買賣超(股)。run tw_market_flow --stock 後讀 tw_flow.json。"""
    k = c["symbol"]
    if k in FG_CACHE: return FG_CACHE[k]
    code = c["symbol"]
    if code not in FG_CACHE:
        try:
            subprocess.run([sys.executable, os.path.join(BASE, "skills/finance/tw-market-flow/tw_market_flow.py"),
                            "--stock", code, "--quiet"], timeout=170, cwd=BASE,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass
    try:
        d = json.load(open(os.path.join(BASE, "macro", "tw_flow.json")))
        f = (d.get("stock") or {}).get("flow") or {}
        if f.get("code") == code and f.get("dates"):
            today = now().strftime("%Y-%m-%d")
            if f["dates"][-1] == today:
                v = f["fg_shares"][-1]
                FG_CACHE[k] = v
                return v
    except Exception:
        pass
    FG_CACHE[k] = None
    return None

INST_CACHE = {}
def yahoo_inst(c):
    """個股當日三大法人買賣超(張)。Yahoo 法人頁為伺服器端渲染，curl 即可解析（免瀏覽器）。
    回傳 (資料日期, {外資/投信/自營商/三大法人: {buy,sell,net(張),streak}})，失敗 (None, None)。"""
    k = c["symbol"]
    if k in INST_CACHE: return INST_CACHE[k]
    code = c["symbol"] + (".TWO" if c.get("board") == "two" else ".TW")
    url = "https://tw.stock.yahoo.com/quote/%s/institutional-trading" % code
    h = None
    for args in (["curl", "-sSL", "-m", "25", "-A", "Mozilla/5.0", url],
                 ["curl", "-sSL", "--doh-url", "https://1.1.1.1/dns-query", "-m", "25", "-A", "Mozilla/5.0", url]):
        try:
            r = subprocess.run(args, timeout=40, capture_output=True)
            t = r.stdout.decode("utf-8", "ignore")
            if len(t) > 50000: h = t; break
        except Exception:
            pass
    res = (None, None)
    if h:
        txt = re.sub("<[^>]+>", " ", h)
        m = re.search(r"資料時間[：:]\s*(\d{4})[-/](\d{2})[-/](\d{2})", txt)
        date = "%s-%s-%s" % m.groups() if m else None
        rows = {}
        for row in re.split(r'<li class="List\(n\)"', h):
            spans = re.findall(r'<span[^>]*>([^<]{1,30})</span>', row)
            if len(spans) >= 4 and spans[0] in ("外資", "投信", "自營商", "三大法人"):
                try:
                    rows[spans[0]] = {"buy": int(spans[1].replace(",", "")),
                                      "sell": int(spans[2].replace(",", "")),
                                      "net": int(spans[3].replace(",", "")),
                                      "streak": spans[4] if len(spans) > 4 else ""}
                except ValueError:
                    pass
        if date and rows: res = (date, rows)
    INST_CACHE[k] = res
    return res

def check_one(chk, c):
    t = chk["type"]
    if t == "price": v = intraday_quote(c)[0]
    elif t == "close": v = last_close(c)
    elif t == "vol_pace": v = vol_pace(c)
    elif t in ("foreign_net_today", "tuit_net_today", "dealer_net_today", "inst_net_today"):
        key = {"foreign_net_today": "外資", "tuit_net_today": "投信", "dealer_net_today": "自營商",
               "inst_net_today": "三大法人"}[t]
        date, rows = yahoo_inst(c)
        if date != now().strftime("%Y-%m-%d") or not rows or key not in rows:
            return (None, None)  # 未到數 → 不告警也不記錄
        v = rows[key]["net"]
    elif t == "foreign_today":
        s = foreign_today_shares(c)
        v = (s / 1000.0) if s is not None else None  # 轉張
        if v is not None and chk["op"] == ">" and chk["value"] == 0:
            return (v > 0, v)
        return (None, None)
    else:
        return (None, None)
    if v is None: return (None, None)
    op = chk["op"]
    ok = (v >= chk["value"] if op == ">=" else v > chk["value"] if op == ">"
          else v <= chk["value"] if op == "<=" else v < chk["value"])
    return (ok, v)

def main():
    mode = None
    force = "--force" in sys.argv
    t = now(); hm = t.hour * 60 + t.minute
    if 9 * 60 <= hm <= 13 * 60 + 35: mode = "intraday"
    elif 17 * 60 + 45 <= hm <= 20 * 60: mode = "postclose"
    for a in sys.argv:
        if a.startswith("--mode="): mode = a.split("=", 1)[1]
    if mode is None and not force: return
    if force and mode is None: mode = "intraday"
    if t.weekday() >= 5: return
    conds = json.load(open(COND))["conditions"]
    seen = set()
    if os.path.exists(SEEN):
        try: seen = set(json.load(open(SEEN)))
        except Exception: pass
    today = t.strftime("%Y-%m-%d")
    fired = []
    for c in [x for x in conds if x["mode"] == mode]:
        key = c["id"] + ":" + today
        if key in seen: continue
        try:
            results = [check_one(ch, c) for ch in c["checks"]]
        except Exception:
            continue  # 單檔資料源異常 → 跳過此條件，不讓整輪掛掉
        if any(ok is None for ok, _ in results):
            continue  # 資料未到位 → 不告警也不記，下次再看
        if all(ok for ok, _ in results):
            detail = "；".join("%s=%s" % (ch["type"], ("%.1f張" % v) if ch["type"] in ("foreign_today", "foreign_net_today", "tuit_net_today", "dealer_net_today", "inst_net_today") else ("%.1f" % v if v is not None else "?"))
                               for ch, (_, v) in zip(c["checks"], results))
            fired.append("[%s] %s（觀測值：%s）" % (c["symbol"], c["desc"], detail))
            seen.add(key)
    if fired:
        print("📟 條件式信號 %s（門檻:scripts/conditions.json 規則比對，非投資建議）" % t.strftime("%m/%d %H:%M"))
        for line in fired: print(line)
    keep = [k for k in seen if k.endswith(today) or k.endswith((t - datetime.timedelta(days=1)).strftime("%Y-%m-%d"))]
    os.makedirs(os.path.dirname(SEEN), exist_ok=True)
    json.dump(sorted(keep)[-1000:], open(SEEN, "w"))

if __name__ == "__main__":
    main()
