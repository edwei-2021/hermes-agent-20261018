#!/usr/bin/env python3
# 美股盤中追蹤器（1207A 起；清單讀 macro/us_track_config.json）。
# cron 每 30 分鐘呼叫（台北 21-23 點 週一~五 ＋ 0-5 點 週二~六 兩個排程）；
# 腳本自行以美東時間判斷正規盤 09:30-16:00（自動含冬/夏令），盤外輸出空＝不推播。
# 12/17 起改為「定時回報」模式：盤中每個 tick 一律推整份清單（無事件閘門、無新聞），
# 15:58-16:10 ET 那則標（收盤）。事件閘門版（價動≥0.8%/MA20/新訊）已由用戶停用。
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
    bar_dt = datetime.datetime.fromtimestamp(closes[-1][0], et.tzinfo)
    last_t = bar_dt.strftime("%H:%M")
    ma20 = prev_day_chg = None
    try:
        d2, q2 = yahoo(s["sym"], "1y", "1d")
        c2 = [c for c in (q2.get("close") or []) if c]
        ma20 = sum(c2[-21:-1]) / 20 if len(c2) >= 21 else None
        tss = d2.get("timestamp") or []
        has_today = bool(tss) and datetime.datetime.fromtimestamp(
            tss[-1], et.tzinfo).strftime("%Y-%m-%d") == et.strftime("%Y-%m-%d")
        if len(c2) >= 3:
            a_, b_ = (c2[-3], c2[-2]) if has_today else (c2[-2], c2[-1])
            prev_day_chg = (b_ / a_ - 1) * 100  # 上一個交易日漲跌%
    except Exception:
        pass
    chg = (px / prev - 1) * 100 if prev else 0.0
    # ── 未來2小時走向信號（透明規則，12/23 起）：每個信號＋1多/-1空 ──
    closes_s = [c for _, c in closes]
    vols = [v or 0 for v in (qd.get("volume") or [])]
    pv = sum(c * v for (t, c), v in zip(closes, vols[max(0, len(vols) - len(closes)):]))
    vv = sum(vols[max(0, len(vols) - len(closes)):])
    vwap = pv / vv if vv > 0 else None
    slope = None
    if len(closes_s) >= 7:
        slope = (closes_s[-1] / closes_s[-7] - 1) * 100  # 近30分鐘漲跌%
    rsi = None
    if len(closes_s) >= 15:
        diffs = [b - a for a, b in zip(closes_s[-15:], closes_s[-14:])]
        up = sum(d for d in diffs if d > 0)
        dn = -sum(d for d in diffs if d < 0)
        rsi = 100.0 * up / (up + dn) if (up + dn) > 0 else 50.0
    or_hi = or_lo = None
    bars_et = [datetime.datetime.fromtimestamp(t, et.tzinfo) for t, _ in closes]
    or_bars = [(c_, b) for (t_, c_), b in zip(closes, bars_et)
               if (b.hour, b.minute) >= (9, 30) and (b.hour * 60 + b.minute) < 10 * 60]
    if len(or_bars) >= 5:
        or_hi = max(c_ for c_, _ in or_bars)
        or_lo = min(c_ for c_, _ in or_bars)
    sig = []
    if vwap:
        sig.append(("VWAP上", 1) if px >= vwap else ("VWAP下", -1))
    if slope is not None:
        if slope > 0.15: sig.append(("30分↑", 1))
        elif slope < -0.15: sig.append(("30分↓", -1))
    if rsi is not None:
        if rsi >= 60: sig.append(("RSI%d多" % rsi, 1))
        elif rsi <= 40: sig.append(("RSI%d空" % rsi, -1))
    if or_hi and or_lo:
        if px > or_hi: sig.append(("破開盤區上", 1))
        elif px < or_lo: sig.append(("破開盤區下", -1))
    # ── 12/25 規則改（用戶核准後經 A/B 回測修正）：僅「爆漲反轉」計票；
    #    暴跌反抽/缺口反彈票在 12/23-24 樣本淨傷害→降為零權重僅展示 ──
    if prev_day_chg is not None and prev_day_chg >= 5:
        sig.append(("爆漲反轉", -2))
    gap = None
    if closes and prev and datetime.datetime.fromtimestamp(
            closes[0][0], et.tzinfo).strftime("%Y-%m-%d") == et.strftime("%Y-%m-%d"):
        gap = (closes[0][1] / prev - 1) * 100
    if gap is not None and abs(gap) >= 2:
        sig.append(("缺口%+.0f%%" % gap, 0))
    if chg >= 2: sig.append(("強涨", 1))
    elif chg <= -2: sig.append(("弱跌", -1))
    score = sum(v for _, v in sig)
    pred = "偏多" if score >= 2 else ("偏空" if score <= -2 else "盤整")
    pred_txt = "%s(%s)" % (pred, "、".join(k for k, _ in sig)) if sig else pred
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
            "vol": vol, "ma20": ma20, "cond_status": cond_status, "last_t": last_t,
            "pred": pred_txt, "score": score,
            "bar_date": bar_dt.strftime("%Y-%m-%d"),
            "age_min": (et - bar_dt).total_seconds() / 60.0}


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
        st_prev = json.load(open(STATE))
    except Exception:
        st_prev = {}

    today = et.strftime("%Y-%m-%d")
    raw = {}
    for s in STOCKS:
        sn = snap_one(s, et)
        if sn:
            raw[s["sym"]] = sn
        time.sleep(0.5)
    if not raw:
        return
    snaps = {k: v for k, v in raw.items()
             if v.get("bar_date") == today and v.get("age_min") is not None and v["age_min"] <= 35}
    closed_today = st_prev.get("_close_push") == today
    # 收盤偵測改由「K棒過時」判斷（支援 12/24 13:00 ET 提前收盤等半日盤）
    if snaps:
        force = False
    elif (t > 10 * 60 and not closed_today
          and any(v.get("bar_date") == today for v in raw.values())):
        snaps = {k: v for k, v in raw.items() if v.get("bar_date") == today}
        force = True
    else:
        return

    tagtxt = "（收盤）" if force else "（定時）"
    qqq = snap_one({"sym": "QQQ"}, et)
    n_bull = sum(1 for sn in snaps.values() if sn.get("score", 0) >= 2)
    n_bear = sum(1 for sn in snaps.values() if sn.get("score", 0) <= -2)
    L = ["🇺🇸 美股盤中追蹤 %s%s ET%s" % (et.strftime("%m/%d %H:%M"),
        ("｜QQQ %.2f %+.2f%%" % (qqq["px"], qqq["chg"]) if qqq else ""), tagtxt)]
    if qqq:
        L.append("QQQ 未來2小時：%s" % qqq.get("pred", "-"))
    L.append("清單 %d 檔：偏多 %d／偏空 %d／其他盤整" % (len(snaps), n_bull, n_bear))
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
        L.append("%s %s：%.2f %+.1f%%｜日內 %.2f-%.2f｜MA20 %s｜量%s%s\n  ↳ 未來2小時：%s"
                 % (s["sym"], s["name"], sn["px"], sn["chg"], sn["hi"], sn["lo"], ma_txt, volw, flag,
                    sn.get("pred", "-")))
    print("\n".join(L))

    st_new = {}
    for sym, sn in snaps.items():
        st_new[sym] = {"last_price": sn["px"], "cond": sn["cond_status"]}
    st_new["_ts"] = now_utc.isoformat()
    st_new["_close_push"] = et.strftime("%Y-%m-%d") if force else st_prev.get("_close_push")
    json.dump(st_new, open(STATE, "w"))


if __name__ == "__main__":
    main()
