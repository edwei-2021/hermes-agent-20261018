#!/usr/bin/env python3
# 盤中多檔個股追蹤器（股票清單讀 macro/track_config.json → {"stocks":[...]}；
# 12/03 起＝瑞昱2379／台積電2330／雙鴻3324／光聖6442）。
# 每分鐘排程呼叫；任一檔價動≥0.8%／條件狀態改變／有新聞 → 推整則（含全部檔快照）；
# 否則每≥9分鐘心跳一次；其餘輸出空＝不推播。
# 截止時間 macro/track_until.txt（ISO）；過期/盤外/週末輸出空。
import subprocess, json, os, re, html, csv, datetime, urllib.parse, time

HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = os.path.join(HOME, "macro")
CFG = json.load(open(os.path.join(M, "track_config.json")))
STOCKS = CFG["stocks"]
SEEN = os.path.join(M, "track_seen_multi.json")
STATE = os.path.join(M, "track_push_state_multi.json")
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


def mis_quote(s):
    # MIS 逗號多檔實測回空 → 逐檔取；otc（上櫃）同端點 ex_ch=otc_<code>..tw
    u = "https://mis.twse.com.tw/stock/api/getStockInfo.jsp?ex_ch=%s_%s.tw&json=1&delay=0" % (s["ex"], s["code"])
    r = subprocess.run(["curl", "-sSL", "--doh-url", "https://1.1.1.1/dns-query", "-m", "12", "-A", "Mozilla/5.0", "-H", "Referer: https://mis.twse.com.tw/stock/fibest.jsp", u], capture_output=True, text=True)
    it = json.loads(r.stdout)["msgArray"][0]
    last = it.get("z") or "-"
    if last in ("", "-") and isinstance(it.get("trade"), dict):
        last = it["trade"].get("z", "-")
    t = (it.get("t") or "").strip()
    return {
        "px": float(last), "prev": float(it["y"]),
        "hi": float(it["h"]), "lo": float(it["l"]),
        "vol_sh": int(float(it.get("v") or 0)) * 1000,
        "bid": (it.get("b") or "").split("_")[0], "ask": (it.get("a") or "").split("_")[0],
        "last_t": t[:5] if len(t) == 8 else datetime.datetime.now(CST).strftime("%H:%M"),
    }


def snap_one(s, now):
    """單檔快照；回 dict 或 None。"""
    avg20v, ma20 = None, None
    try:
        d5, q5 = yahoo(s["yahoo"], "1mo", "1d")
        v5 = [v for v in (q5.get("volume") or []) if v]
        avg20v = sum(v5[-21:-1]) / 20 if len(v5) >= 21 else (sum(v5) / len(v5) if v5 else None)
        d2, q2 = yahoo(s["yahoo"], "2y", "1d")
        c2 = [c for c in (q2.get("close") or []) if c]
        ma20 = sum(c2[-21:-1]) / 20 if len(c2) >= 21 else None
    except Exception:
        pass
    src = "MIS即時"
    try:
        q = mis_quote(s)
        px, prev, hi_d, lo_d, cum_vol, last_t = q["px"], q["prev"], q["hi"], q["lo"], q["vol_sh"], q["last_t"]
        try:  # tick 存檔（不推播）
            tp = os.path.join(M, "track_ticks_%s_%s.csv" % (s["code"], now.strftime("%Y-%m-%d")))
            new = not os.path.exists(tp)
            with open(tp, "a", newline="") as f:
                w = csv.writer(f)
                if new:
                    w.writerow(["log_time", "quote_time", "price", "cum_volume_shares", "bid1", "ask1"])
                w.writerow([now.strftime("%H:%M:%S"), q["last_t"], q["px"], q["vol_sh"], q["bid"], q["ask"]])
        except Exception:
            pass
        ba = "｜買賣一 %s/%s" % (q["bid"], q["ask"]) if q["bid"] and q["ask"] else ""
    except Exception:
        src = "Yahoo(延遲)"
        ba = ""
        try:
            d, qd = yahoo(s["yahoo"], "1d", "5m")
            pairs = [(tt, c) for tt, c in zip(d["timestamp"], qd["close"]) if c]
            px = pairs[-1][1]
            last_t = datetime.datetime.fromtimestamp(pairs[-1][0], CST).strftime("%H:%M")
            cum_vol = sum(v for v in (qd.get("volume") or []) if v)
            highs = [h for h in (qd.get("high") or []) if h]; lows = [l for l in (qd.get("low") or []) if l]
            hi_d, lo_d = (max(highs), min(lows)) if highs and lows else (px, px)
            prev = px
        except Exception:
            return None
    chg = (px / prev - 1) * 100 if prev else 0
    el = max(0, min(270, (now.hour * 60 + now.minute) - 9 * 60))
    pace = cum_vol / (avg20v * el / 270.0) if avg20v and el > 40 else None
    BUY, CONF, SELL = s.get("buy_zone"), s.get("confirm"), s.get("sell_zone")
    cond = []
    if BUY and px <= BUY:
        cond.append("買進區內(≤%s)" % BUY)
    if CONF and px >= CONF:
        cond.append("確認線以上(≥%s)" % CONF)
    if SELL and px >= SELL:
        cond.append("賣出區內(≥%s)" % SELL)
    if ma20 and px < ma20:
        cond.append("跌破MA20")
    cond_status = ("MA20上" if ma20 and px >= ma20 else ("MA20下" if ma20 else "MA20?")) \
        + ("|≤%s" % BUY if BUY and px <= BUY else ("|>%s" % BUY if BUY else "")) \
        + ("|≥%s" % CONF if CONF and px >= CONF else "") \
        + ("|≥%s" % SELL if SELL and px >= SELL else "")
    return {"src": src, "px": px, "chg": chg, "hi": hi_d, "lo": lo_d, "ba": ba,
            "vol": cum_vol, "pace": pace, "ma20": ma20, "cond": cond,
            "cond_status": cond_status, "last_t": last_t}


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
    try:
        st_prev = json.load(open(STATE))
    except Exception:
        st_prev = {}

    snaps, news, new_seen = {}, [], set()
    news_tick = now.minute % 5 == 0  # 12 檔全查太頻繁：新聞每 5 分鐘查乙次（seen 去重）
    for s in STOCKS:
        sn = snap_one(s, now)
        if sn:
            snaps[s["code"]] = sn
        time.sleep(0.6)  # MIS 逐檔查詢間隔，避免短間隔連查限流
        if not news_tick:
            continue
        for tag, q in (("📰", s.get("news_zh")), ("🌍", s.get("news_en"))):
            if not q:
                continue
            try:
                if tag == "📰":
                    url = "https://news.google.com/rss/search?q=%s%%20when:1d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant" % urllib.parse.quote(q)
                else:
                    url = "https://news.google.com/rss/search?q=%s%%20when:1d&hl=en-US&gl=US&ceid=US:en" % urllib.parse.quote(q)
                xml = curl(url)
                titles = re.findall(r"<title>(.*?)</title>", xml, re.S)[1:]
                cnt = 0
                for ti in titles:
                    ti = html.unescape(html.unescape(ti)).strip()
                    if not ti or ti in seen or ti in ("Google 新聞", "Google News") or cnt >= 2:
                        continue
                    news.append("%s%s %s" % (tag, s["name"], ti))
                    new_seen.add(ti)
                    cnt += 1
            except Exception:
                pass
    if not snaps:
        return

    try:
        di, qi = yahoo("%5ETWII", "1d", "5m")
        ci = [c for c in (qi.get("close") or []) if c]
        idx = ci[-1] if ci else 0
    except Exception:
        idx = 0

    # --- 推播閘門（任一檔觸發即推整則） ---
    reasons = []
    for code, sn in snaps.items():
        p = st_prev.get(code) or {}
        lp = p.get("last_price")
        if lp and abs(sn["px"] / lp - 1) >= 0.008:
            reasons.append("%s較上推%+.1f%%" % (code, (sn["px"] / lp - 1) * 100))
        if p.get("cond") not in (None, sn["cond_status"]):
            reasons.append("%s狀態%s→%s" % (code, p.get("cond"), sn["cond_status"]))
    lts = st_prev.get("_ts")
    since_min = 999
    if lts:
        try:
            since_min = (now - datetime.datetime.fromisoformat(lts)).total_seconds() / 60
        except Exception:
            pass
    force = t >= 13 * 60 + 32
    if not (reasons or news or since_min >= 9 or force):
        json.dump(sorted(seen | new_seen)[-600:], open(SEEN, "w"))
        return

    parts = reasons + (["新訊"] if news else [])
    tagtxt = "（" + "、".join(parts) + "）" if parts else "（心跳）"
    src = "MIS即時" if all(sn["src"] == "MIS即時" for sn in snaps.values()) else "混合(部分Yahoo延遲)"
    L = ["⏱ 盤中追蹤 %s %s%s" % (now.strftime("%H:%M"), src, tagtxt)]
    for s in STOCKS:
        code = s["code"]
        sn = snaps.get(code)
        if not sn:
            L.append("%s %s：資料未取得" % (code, s["name"]))
            continue
        line = "%s %s %.0f（%+.2f%%）高%.0f/低%.0f" % (code, s["name"], sn["px"], sn["chg"], sn["hi"], sn["lo"])
        if sn["ba"]:
            line += sn["ba"]
        s2 = "｜%.0f萬股" % (sn["vol"] / 10000)
        if sn["pace"]:
            s2 += "，量%.1fx" % sn["pace"]
        if sn["ma20"]:
            s2 += "｜MA20 %.1f(%+.1f%%)" % (sn["ma20"], (sn["px"] / sn["ma20"] - 1) * 100)
        L.append(line + s2)
        if sn["cond"]:
            L.append("　└ " + "；".join(sn["cond"]))
    if idx:
        L.append("加權 %.0f" % idx)
    L.extend(news[:6])
    if force:
        for s in STOCKS:
            try:
                tp = os.path.join(M, "track_ticks_%s_%s.csv" % (s["code"], now.strftime("%Y-%m-%d")))
                rows = list(csv.DictReader(open(tp)))
                pre = [r for r in rows if r["log_time"] < "13:25:00"]
                post = [r for r in rows if r["log_time"] >= "13:30:20"]
                if pre and post:
                    avol = int(float(post[-1]["cum_volume_shares"])) - int(float(pre[-1]["cum_volume_shares"]))
                    aprice = float(post[-1]["price"])
                    last_cont = pre[-1]
                    ap = os.path.join(M, "track_auction_%s_%s.csv" % (s["code"], now.strftime("%Y-%m-%d")))
                    with open(ap, "w", newline="") as f:
                        w = csv.writer(f)
                        w.writerow(["field", "value", "note"])
                        w.writerow(["auction_clear_price", aprice, "MIS z 13:30後首筆＝正式收盤價"])
                        w.writerow(["auction_volume_shares", avol, "13:24最後tick(%s)至13:30後首tick(%s) MIS累計差；尾段含入連續成交" % (pre[-1]["quote_time"], post[0]["log_time"])])
                        w.writerow(["continuous_last_price", last_cont["price"], "連續交易最後記錄價 %s" % last_cont["quote_time"]])
                    L.append("%s 收盤撮合(官方MIS)：撮合 %.0f｜%.1f 萬股｜連續段最後 %.0f（%s）" % (s["code"], aprice, avol / 10000, float(last_cont["price"]), last_cont["quote_time"]))
            except Exception:
                pass
        L.append("（個股法人/資券為盤後資料，約18:00後由盤後監控另行推播）")

    json.dump(sorted(seen | new_seen)[-600:], open(SEEN, "w"))
    new_st = {"_ts": now.isoformat()}
    for code, sn in snaps.items():
        new_st[code] = {"last_price": sn["px"], "cond": sn["cond_status"]}
    json.dump(new_st, open(STATE, "w"))
    print("\n".join(L))


if __name__ == "__main__":
    main()
