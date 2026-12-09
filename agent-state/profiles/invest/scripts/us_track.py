#!/usr/bin/env python3
# 美股盤中追蹤器（1207A 起；清單讀 macro/us_track_config.json）。
# cron 每 5 分鐘呼叫（台北 21-23 點 週一~五 ＋ 0-5 點 週二~六 兩個排程）；
# 腳本自行以美東時間判斷正規盤 09:30-16:00（自動含冬/夏令），盤外輸出空＝不推播。
# 推播閘門（任一檔觸發即推整則）：價動≥0.8%（對上次推播）／MA20 上下或漲跌幅≥2% 狀態變／新訊；
# 否則每≥15 分鐘心跳；15:58-16:10 ET 收盤強制一則（每日乙次）。
import subprocess, json, os, re, html, csv, datetime, urllib.parse, time

HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = os.path.join(HOME, "macro")
CFG = json.load(open(os.path.join(M, "us_track_config.json")))
STOCKS = CFG["stocks"]
STATE = os.path.join(M, "us_track_push_state.json")
SEEN = os.path.join(M, "us_track_seen.json")
CST = datetime.timezone(datetime.timedelta(hours=8))


def et_now(now_utc=None):
    """美東時間（含夏令自動）：3月第二個週日 02:00 ~ 11月第一個週日 02:00 為 EDT(UTC-4)，否則 EST(UTC-5)。"""
    n = now_utc or datetime.datetime.now(datetime.timezone.utc)
    y = n.year
    UTC = datetime.timezone.utc
    d = datetime.datetime(y, 3, 1, 7, tzinfo=UTC)  # 3月第二個週日 02:00 EDT ≈ 07:00 UTC
    d = d + datetime.timedelta(days=(6 - d.weekday()) % 7 + 7)  # → 第二個週日
    d2 = datetime.datetime(y, 11, 1, 6, tzinfo=UTC)
    d2 = d2 + datetime.timedelta(days=(6 - d2.weekday()) % 7)
    off = 4 if d <= n < d2 else 5
    return n.astimezone(datetime.timezone(datetime.timedelta(hours=-off)))


def curl(url):
    r = subprocess.run(["curl", "-sS", "--doh-url", "https://1.1.1.1/dns-query",
                        "-m", "20", url, "-A", "Mozilla/5.0"], capture_output=True, text=True)
    return r.stdout


def yahoo(sym, rng, itv):
    u = "https://query1.finance.yahoo.com/v8/finance/chart/%s?range=%s&interval=%s" % (sym, rng, itv)
    d = json.loads(curl(u))["chart"]["result"][0]
    qd = d["indicators"]["quote"]
    qd = qd[0] if isinstance(qd, list) else qd
    return d, qd


def snap_one(s, et):
    """單檔快照；回 dict 或 None。px 用 Yahoo meta（美股延遲約15分）。"""
    try:
        d, qd = yahoo(s["sym"], "1d", "5m")
    except Exception:
        return None
    meta = d.get("meta", {})
    closes = [(t, c) for t, c in zip(d.get("timestamp") or [], qd.get("close") or []) if c]
    if not closes:
        return None
    px = meta.get("regularMarketPrice") or closes[-1][1]
    prev = meta.get("regularMarketPreviousClose") or meta.get("chartPreviousClose")
    highs = [h for h in (qd.get("high") or []) if h]
    lows = [l for l in (qd.get("low") or []) if l]
    hi_d, lo_d = (max(highs), min(lows)) if highs and lows else (px, px)
    vol = sum(v for v in (qd.get("volume") or []) if v)
    last_t = datetime.datetime.fromtimestamp(closes[-1][0], et.tzinfo).strftime("%H:%M")
    ma20 = None
    try:
        _, q2 = yahoo(s["sym"], "1y", "1d")
        c2 = [c for c in (q2.get("close") or []) if c]
        ma20 = sum(c2[-21:-1]) / 20 if len(c2) >= 21 else None
    except Exception:
        pass
    chg = (px / prev - 1) * 100 if prev else 0.0
    cond_status = ("MA20上" if ma20 and px >= ma20 else ("MA20下" if ma20 else "MA20?")) \
        + ("|漲≥2%" if chg >= 2 else ("|跌≤-2%" if chg <= -2 else ""))
    # tick 存檔（每檔每日乙檔 CSV）
    try:
        tp = os.path.join(M, "us_track_ticks_%s_%s.csv" % (s["sym"], et.strftime("%Y-%m-%d")))
        new = not os.path.exists(tp)
        with open(tp, "a", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["log_time_et", "bar_time_et", "price", "day_high", "day_low", "cum_volume"])
            w.writerow([et.strftime("%H:%M:%S"), last_t, px, hi_d, lo_d, vol])
    except Exception:
        pass
    return {"px": px, "prev": prev, "chg": chg, "hi": hi_d, "lo": lo_d,
            "vol": vol, "ma20": ma20, "cond_status": cond_status, "last_t": last_t}


def main():
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    et = et_now(now_utc)
    if et.weekday() >= 5:
        return
    t = et.hour * 60 + et.minute
    if t < 9 * 60 + 30 or t > 16 * 60 + 10:
        return
    force_close = 15 * 60 + 58 <= t <= 16 * 60 + 10

    try:
        seen = set(json.load(open(SEEN)))
    except Exception:
        seen = set()
    try:
        st_prev = json.load(open(STATE))
    except Exception:
        st_prev = {}

    snaps, news, new_seen = {}, [], set()
    news_tick = et.minute % 10 < 5  # 新聞每 10 分鐘一個檢查窗（seen 去重）
    for s in STOCKS:
        sn = snap_one(s, et)
        if sn:
            snaps[s["sym"]] = sn
        time.sleep(0.5)
        if news_tick and s.get("news"):
            try:
                url = "https://news.google.com/rss/search?q=%s%%20when:1d&hl=en-US&gl=US&ceid=US:en" % urllib.parse.quote(s["news"])
                xml = curl(url)
                titles = re.findall(r"<title>(.*?)</title>", xml, re.S)[1:]
                cnt = 0
                for ti in titles:
                    ti = html.unescape(html.unescape(ti)).strip()
                    if not ti or ti in seen or ti == "Google News" or cnt >= 2:
                        continue
                    news.append("🌍%s %s" % (s["sym"], ti))
                    new_seen.add(ti)
                    cnt += 1
            except Exception:
                pass
    if not snaps:
        return

    reasons = []
    for sym, sn in snaps.items():
        p = st_prev.get(sym) or {}
        lp = p.get("last_price")
        if lp and abs(sn["px"] / lp - 1) >= 0.008:
            reasons.append("%s較上推%+.1f%%" % (sym, (sn["px"] / lp - 1) * 100))
        if p.get("cond") not in (None, sn["cond_status"]):
            reasons.append("%s狀態%s→%s" % (sym, p.get("cond"), sn["cond_status"]))
    lts = st_prev.get("_ts")
    since_min = 999
    if lts:
        try:
            since_min = (now_utc - datetime.datetime.fromisoformat(lts)).total_seconds() / 60
        except Exception:
            pass
    closed_today = st_prev.get("_close_push") == et.strftime("%Y-%m-%d")
    force = force_close and not closed_today
    if not (reasons or news or since_min >= 15 or force):
        json.dump(sorted(seen | new_seen)[-600:], open(SEEN, "w"))
        return

    parts = reasons + (["新訊"] if news else [])
    tagtxt = "（" + "、".join(parts) + "）" if parts else ("（收盤）" if force else "（心跳）")
    L = ["🇺🇸 美股盤中追蹤 %s %s ET%s" % (et.strftime("%m/%d %H:%M"), "常規", tagtxt)]
    for s in STOCKS:
        sn = snaps.get(s["sym"])
        if not sn:
            continue
        mv = sn["ma20"]
        ma_txt = ("%.1f%s" % (mv, "上" if sn["px"] >= mv else "下")) if mv else "?"
        flag = ""
        if "漲≥2%" in sn["cond_status"]:
            flag = "｜⬆漲≥2%"
        elif "跌≤-2%" in sn["cond_status"]:
            flag = "｜⬇跌≤-2%"
        volw = "%.0f萬股" % (sn["vol"] / 10000) if sn["vol"] >= 10000 else "%d股" % sn["vol"]
        L.append("%s %s：%.2f %+.1f%%｜日內 %.2f-%.2f｜MA20 %s｜量%s%s"
                 % (s["sym"], s["name"], sn["px"], sn["chg"], sn["hi"], sn["lo"], ma_txt, volw, flag))
    if news:
        L.append("📰 新訊(近1日)")
        L += ["· " + n for n in news[:8]]
    print("\n".join(L))

    st_new = {}
    for sym, sn in snaps.items():
        st_new[sym] = {"last_price": sn["px"], "cond": sn["cond_status"]}
    st_new["_ts"] = now_utc.isoformat()
    st_new["_close_push"] = et.strftime("%Y-%m-%d") if force else st_prev.get("_close_push")
    json.dump(st_new, open(STATE, "w"))
    json.dump(sorted(seen | new_seen)[-600:], open(SEEN, "w"))


if __name__ == "__main__":
    main()
