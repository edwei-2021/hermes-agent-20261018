#!/usr/bin/env python3
# 盤中個股追蹤器（設定檔 macro/track_config.json 決定股票；12/02 起＝光聖 6442）。
# 證交所 MIS 即時價量（備援 Yahoo，延遲約15-20分）＋大盤＋國內外新聞增量。
# 推播規則：每分鐘被排程呼叫；價動≥0.8%、條件狀態改變、或有新聞 → 立即推；
# 否則每≥9分鐘心跳推一次；其餘輸出空＝不推播。
# 截止時間 macro/track_until.txt（ISO）；過期/盤外/週末輸出空。
import subprocess, json, os, re, html, csv, datetime

HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(HOME, "macro", "track_config.json")))
CODE, NAME, YH, EX = CFG["code"], CFG["name"], CFG["yahoo"], CFG.get("ex", "tse")
BUY, CONF, SELL = CFG.get("buy_zone"), CFG.get("confirm"), CFG.get("sell_zone")
M = os.path.join(HOME, "macro")
SEEN = os.path.join(M, "track_seen_%s.json" % CODE)
STATE = os.path.join(M, "track_push_state_%s.json" % CODE)
UNTIL = os.path.join(M, "track_until.txt")
CST = datetime.timezone(datetime.timedelta(hours=8))


def curl(url):
    r = subprocess.run(["curl", "-sS", "--doh-url", "https://1.1.1.1/dns-query", "-m", "20", url, "-A", "Mozilla/5.0"], capture_output=True, text=True)
    return r.stdout


def yahoo(sym, rng, itv):
    u = "https://query1.finance.yahoo.com/v8/finance/chart/%s?range=%s&interval=%s" % (sym, rng, itv)
    d = json.loads(curl(u))["chart"]["result"][0]
    qd = d["indicators"]["quote"]
    qd = qd[0] if isinstance(qd, list) else qd
    return d, qd


def mis_quote():
    u = "https://mis.twse.com.tw/stock/api/getStockInfo.jsp?ex_ch=%s_%s.tw&json=1&delay=0" % (EX, CODE)
    r = subprocess.run(["curl", "-sSL", "--doh-url", "https://1.1.1.1/dns-query", "-m", "12", "-A", "Mozilla/5.0", "-H", "Referer: https://mis.twse.com.tw/stock/fibest.jsp", u], capture_output=True, text=True)
    it = json.loads(r.stdout)["msgArray"][0]
    last = it.get("z") or "-"
    if last in ("", "-") and isinstance(it.get("trade"), dict):
        last = it["trade"].get("z", "-")
    t = (it.get("t") or "").strip()
    return {
        "px": float(last), "prev": float(it["y"]), "o": float(it["o"]),
        "hi": float(it["h"]), "lo": float(it["l"]),
        "vol_sh": int(float(it.get("v") or 0)) * 1000,
        "bid": (it.get("b") or "").split("_")[0], "ask": (it.get("a") or "").split("_")[0],
        "last_t": t[:5] if len(t) == 8 else datetime.datetime.now(CST).strftime("%H:%M"),
    }


def main():
    now = datetime.datetime.now(CST)
    if now.weekday() >= 5:
        return
    t = now.hour * 60 + now.minute
    if t < 9 * 60 - 5 or t > 13 * 60 + 51:
        return
    try:
        until = datetime.datetime.fromisoformat(open(UNTIL).read().strip())
    except Exception:
        return
    if now > until:
        return

    try:
        seen = set(json.load(open(SEEN)))
    except Exception:
        seen = set()
    new_seen = set()
    try:
        st_prev = json.load(open(STATE))
    except Exception:
        st_prev = {}

    # --- 日線參考（20日均量、MA20 用昨日為止）---
    d5, q5 = yahoo(YH, "1mo", "1d")
    c5 = [c for c in q5["close"] if c]
    v5 = [v for v in q5["volume"] if v]
    avg20v = sum(v5[-21:-1]) / 20 if len(v5) >= 21 else (sum(v5) / len(v5) if v5 else 0)
    d2, q2 = yahoo(YH, "2y", "1d")
    c2 = [c for c in q2["close"] if c]
    ma20 = sum(c2[-21:-1]) / 20

    # --- 即時價量：MIS 優先，Yahoo 備援 ---
    src = "MIS即時"
    try:
        q = mis_quote()
        px, prev, hi_d, lo_d, cum_vol, last_t = q["px"], q["prev"], q["hi"], q["lo"], q["vol_sh"], q["last_t"]
        try:  # 盤中逐輪 tick 存檔（不推播）
            tp = os.path.join(M, "track_ticks_%s_%s.csv" % (CODE, now.strftime("%Y-%m-%d")))
            new = not os.path.exists(tp)
            with open(tp, "a", newline="") as f:
                w = csv.writer(f)
                if new:
                    w.writerow(["log_time", "quote_time", "price", "cum_volume_shares", "bid1", "ask1"])
                w.writerow([now.strftime("%H:%M:%S"), q["last_t"], q["px"], q["vol_sh"], q["bid"], q["ask"]])
        except Exception:
            pass
        ba = "｜買賣一 %.0f/%.0f" % (float(q["bid"]), float(q["ask"])) if q["bid"] and q["ask"] else ""
    except Exception:
        src = "Yahoo(延遲15-20分)"
        ba = ""
        d, qd = yahoo(YH, "1d", "5m")
        pairs = [(tt, c) for tt, c in zip(d["timestamp"], qd["close"]) if c]
        px = pairs[-1][1]
        last_t = datetime.datetime.fromtimestamp(pairs[-1][0], CST).strftime("%H:%M")
        cum_vol = sum(v for v in qd["volume"] if v)
        highs = [h for h in qd["high"] if h]; lows = [l for l in qd["low"] if l]
        hi_d, lo_d = (max(highs), min(lows)) if highs and lows else (px, px)
        prev = c5[-2] if len(c5) >= 2 else px

    chg = (px / prev - 1) * 100
    el = max(0, min(270, (now.hour * 60 + now.minute) - 9 * 60))
    pace = cum_vol / (avg20v * el / 270.0) if avg20v and el > 40 else None

    try:
        di, qi = yahoo("%5ETWII", "1d", "5m")
        ci = [c for c in qi["close"] if c]
        idx = ci[-1] if ci else 0
    except Exception:
        idx = 0

    cond = []
    if BUY and px <= BUY:
        cond.append("買進區內(≤%d)" % BUY)
    if CONF and px >= CONF:
        cond.append("確認線以上(≥%d)" % CONF)
    if SELL and px >= SELL:
        cond.append("賣出區內(≥%d)" % SELL)
    if px < ma20:
        cond.append("跌破MA20")
    cond_status = ("MA20上" if px >= ma20 else "MA20下") \
        + ("|≤%d" % BUY if BUY and px <= BUY else ("|>%d" % BUY if BUY else "")) \
        + ("|≥%d" % CONF if CONF and px >= CONF else "") \
        + ("|≥%d" % SELL if SELL and px >= SELL else "")

    news = []
    for tag, q in (("📰國內", CFG.get("news_zh", NAME)), ("🌍海外", CFG.get("news_en", CODE))):
        try:
            if tag == "📰國內":
                url = "https://news.google.com/rss/search?q=%s%%20when:1d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant" % urllib_parse.quote(q)
            else:
                url = "https://news.google.com/rss/search?q=%s%%20when:1d&hl=en-US&gl=US&ceid=US:en" % urllib_parse.quote(q)
            xml = curl(url)
            titles = re.findall(r"<title>(.*?)</title>", xml, re.S)[1:]
            cnt = 0
            for ti in titles:
                ti = html.unescape(html.unescape(ti)).strip()
                if not ti or ti in seen or ti in ("Google 新聞", "Google News") or cnt >= 3:
                    continue
                news.append("%s %s" % (tag, ti))
                new_seen.add(ti)
                cnt += 1
        except Exception:
            pass

    # --- 推播閘門 ---
    lp = st_prev.get("last_price")
    lts = st_prev.get("last_ts")
    moved = lp is None or abs(px / lp - 1) >= 0.008
    status_changed = st_prev.get("cond") not in (None, cond_status)
    since_min = 999
    if lts:
        try:
            since_min = (now - datetime.datetime.fromisoformat(lts)).total_seconds() / 60
        except Exception:
            pass
    force = t >= 13 * 60 + 32  # 收盤後每輪必推
    if not (moved or status_changed or news or since_min >= 9 or force):
        json.dump(sorted(seen | new_seen)[-400:], open(SEEN, "w"))
        return

    reason = []
    if lp and moved:
        reason.append("較上推%+.1f%%" % ((px / lp - 1) * 100))
    if st_prev.get("cond") and status_changed:
        reason.append("狀態 %s→%s" % (st_prev.get("cond"), cond_status))
    if news:
        reason.append("新訊")
    tag = "（" + "、".join(reason) + "）" if reason else "（心跳）"

    L = ["⏱ %s %s %s %s%s" % (NAME, CODE, last_t, src, tag)]
    L.append("現值 %.0f（%+.2f%%）｜日高 %.0f / 低 %.0f%s" % (px, chg, hi_d, lo_d, ba))
    s = "成交 %.0f 萬股" % (cum_vol / 10000)
    if pace:
        s += "｜20日均量节奏 %.1f 倍" % pace
    L.append(s + "｜MA20(昨日止) %.1f（現值%+.1f%%）" % (ma20, (px / ma20 - 1) * 100))
    if idx:
        L.append("加權 %.0f" % idx)
    if cond:
        L.append("條件：" + "；".join(cond))
    L.extend(news)
    if force:
        try:
            tp = os.path.join(M, "track_ticks_%s_%s.csv" % (CODE, now.strftime("%Y-%m-%d")))
            rows = list(csv.DictReader(open(tp)))
            pre = [r for r in rows if r["log_time"] < "13:25:00"]
            post = [r for r in rows if r["log_time"] >= "13:30:20"]
            if pre and post:
                avol = int(float(post[-1]["cum_volume_shares"])) - int(float(pre[-1]["cum_volume_shares"]))
                aprice = float(post[-1]["price"])
                last_cont = pre[-1]
                ap = os.path.join(M, "track_auction_%s_%s.csv" % (CODE, now.strftime("%Y-%m-%d")))
                with open(ap, "w", newline="") as f:
                    w = csv.writer(f)
                    w.writerow(["field", "value", "note"])
                    w.writerow(["auction_clear_price", aprice, "MIS z 13:30後首筆＝正式收盤價"])
                    w.writerow(["auction_volume_shares", avol, "13:24最後tick(%s)至13:30後首tick(%s) MIS累計差；最後成交%s前含入連續時段" % (pre[-1]["quote_time"], post[0]["log_time"], pre[-1]["quote_time"])])
                    w.writerow(["continuous_last_price", last_cont["price"], "連續交易最後記錄價 %s" % last_cont["quote_time"]])
                    w.writerow(["continuous_last_cum", last_cont["cum_volume_shares"], "shares"])
                L.append("收盤撮合(官方MIS)：撮合 %.0f｜撮合量 %.1f 萬股｜連續段最後 %.0f（%s）" % (aprice, avol / 10000, float(last_cont["price"]), last_cont["quote_time"]))
        except Exception:
            pass
        L.append("（個股外資/投信/融資為盤後資料，約18:00後由盤後監控另行推播）")

    seen |= new_seen
    json.dump(sorted(seen)[-400:], open(SEEN, "w"))
    json.dump({"last_price": px, "last_ts": now.isoformat(), "cond": cond_status}, open(STATE, "w"))
    print("\n".join(L))


import urllib.parse as urllib_parse  # noqa: E402

if __name__ == "__main__":
    main()
