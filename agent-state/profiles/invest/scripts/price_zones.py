#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""watchlist 台股價格區間統計（每日第一份報告的買進/賣出建議資料來源）。
只輸出客觀統計；區間建議由報告依規則化推導撰寫。
用法: python3 scripts/price_zones.py [--symbols 2379 3324]
資料: Yahoo 2 年日 K（上市 .TW / 上櫃 .TWO，watchlist.json board 欄）。"""
import json, os, subprocess, statistics as st, sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WL = json.load(open(os.path.join(BASE, "watchlist.json")))
if isinstance(WL, dict): WL = WL.get("watchlist", WL.get("items", []))

def curl(url):
    # 依序嘗試：query1/query2 × 一般DNS/DoH × 兩輪（edge 節點、DoH 端點、429 限流皆可能暫時發生）
    import time
    last_err = None
    for rnd in range(2):
        if rnd:
            time.sleep(4)
        for u in (url, url.replace("query1.", "query2.")):
            for doh in (False, True):
                cmd = ["curl", "-sS", "-m", "15", u, "-A", "Mozilla/5.0"]
                if doh:
                    cmd[1:1] = ["--doh-url", "https://1.1.1.1/dns-query"]
                r = subprocess.run(cmd, capture_output=True, text=True)
                try:
                    return json.loads(r.stdout)
                except Exception as e:
                    last_err = e
    raise last_err

def zones(code, board, lang="zh"):
    sym = code if lang == "en" else code + (".TWO" if board == "two" else ".TW")
    d = curl("https://query1.finance.yahoo.com/v8/finance/chart/%s?range=2y&interval=1d" % sym)
    r = d["chart"]["result"][0]
    qd = r["indicators"]["quote"]
    qd = qd[0] if isinstance(qd, list) else qd
    c = [x for x in qd["close"] if x]
    note = ""
    if len(c) < 250:
        d = curl("https://query1.finance.yahoo.com/v8/finance/chart/%s?range=1y&interval=1d" % sym)
        r = d["chart"]["result"][0]
        qd = r["indicators"]["quote"]
        qd = qd[0] if isinstance(qd, list) else qd
        c = [x for x in qd["close"] if x]
        note = "｜上市未滿2年，樣本 %d 日" % len(c)
    n = len(c)
    def ma(k): return sum(c[-k:]) / k if n >= k else None
    yr = sorted(c[-252:]); cur = c[-1]
    pct = 100.0 * sum(1 for x in yr if x <= cur) / len(yr)
    dec = {int(p * 100): yr[int(len(yr) * p)] for p in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)}
    def fwd(i, k): return c[i + k] / c[i] - 1
    def rate(k):
        fr = [fwd(i, k) for i in range(0, n - k)]
        if not fr: return None
        return (100.0 * sum(1 for x in fr if x > 0) / len(fr), sorted(fr)[len(fr) // 2] * 100)
    r5 = [c[i] / c[i - 1] - 1 for i in range(1, n)]
    r5f = sorted(fwd(i, 5) for i in range(max(0, n - 257), n - 5))
    qs = [r5f[int(len(r5f) * q)] * 100 for q in (0.05, 0.25, 0.5, 0.75, 0.95)]
    wstd = st.pstdev([c[i] / c[i - 5] - 1 for i in range(5, n)]) * 100
    vols = [x for x in qd["volume"] if x]
    v520 = (sum(vols[-6:-1]) / 5) / (sum(vols[-21:-1]) / 20) if len(vols) > 21 else None
    out = []
    out.append("### %s 現值 %.1f | 252日分位 %.0f%% | 區間 %.1f~%.1f(距高 %.1f%%)%s" % (
        code, cur, pct, min(yr), max(yr), (cur / max(yr) - 1) * 100, note))
    out.append("MA5 %.1f | MA20 %.1f | MA60 %.1f | MA120 %.1f | MA240 %.1f（現值%s）" % tuple(
        [ma(5) or 0, ma(20) or 0, ma(60) or 0, ma(120) or 0, ma(240) or 0,
         "上" if ma(20) and cur > ma(20) else "下"]))
    out.append("分位價 10:%.0f 20:%.0f 30:%.0f 40:%.0f 50:%.0f 60:%.0f 70:%.0f 80:%.0f 90:%.0f" % tuple(dec.values()))
    a, b = rate(5) or (0, 0); a2, b2 = rate(20) or (0, 0)
    out.append("無條件勝率 5日 %.0f%%(中位%.1f%%) 20日 %.0f%%(中位%.1f%%) | 週std %.1f%% 日std %.2f%% | 量比5/20 %.2f" % (a, b, a2, b2, wstd, st.pstdev(r5[-252:]) * 100, v520 or 0))
    out.append("5日報酬分位 p5 %.1f%% p25 %.1f%% p50 %.1f%% p75 %.1f%% p95 %.1f%%" % tuple(qs))
    return "\n".join(out) + "\n"

def run_one(code):
    e = by_code.get(code, {"board": "tw", "lang": "en"})  # 清單外代號一律以美股處理
    try:
        return zones(code, e.get("board", "tw"), e.get("lang", "zh"))
    except Exception as ex:
        return "### %s 抓取失敗: %s\n\n" % (code, ex)

from concurrent.futures import ThreadPoolExecutor
want = sys.argv[2:] if len(sys.argv) > 2 and sys.argv[1] == "--symbols" else None
by_code = {e["symbol"]: e for e in WL}
codes = want if want else list(by_code)
with ThreadPoolExecutor(max_workers=2) as ex:
    for text in ex.map(run_one, codes):
        print(text, flush=True)
