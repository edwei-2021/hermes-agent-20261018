#!/usr/bin/env python3
# 1206A 加密貨幣每5分鐘檢查：BTC 現價＋機械式動能統計＋60分觸達預估（僅 BTC；ETH 只以 ETH/BTC 比價當參考，不預測）。推播預估＝池內 A2 shrink（Ed 12-12 指定；pool 不可用時退回 A1）。stdout 非空即推播。
# 推送閘門（與上次「已推播」報告比基準價）：|Δ|≥0.5% 立即推播並註明觸發、基準重設；
# 未達則靜音，連續 4 次檢查（≈20分）未觸發才發一次定期回報（心跳不重設基準）。
# 每則推播附 60 分鐘 ±0.5% 先觸邊界的歷史頻率預估；每 tick 靜默核對，結果排隊搭下一班報告（20分或0.5%觸發）送達，不單獨推播。
# 靜音條件：macro/crypto_until.txt（ISO 時間）過期或不存在 → 輸出空。
# 價格源：CoinGecko 主、Binance 備（區間/K線一律 Binance）；DNS 掛時走 --doh-url。
# 「預測」僅為公開統計的機械判讀（歷史頻率＝過去樣本發生比率，非機率保證），非投資建議。
import subprocess, json, os, sys, datetime, time

HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = os.path.join(HOME, "macro")
HIST = os.path.join(M, "crypto_hist.json")
UNTIL = os.path.join(M, "crypto_until.txt")
STATE = os.path.join(M, "crypto_push_state.json")
PRED = os.path.join(M, "crypto_pred.json")
EVALL = os.path.join(M, "crypto_eval_log.jsonl")
POOLLOG = os.path.join(M, "crypto_pool_log.jsonl")
try:
    import sys as _sys
    _sys.path.insert(0, os.path.expanduser("~/CryptoResearch/strategy/engine"))
    import pool as POOL
except Exception:
    POOL = None
TOUCHBARS = {}  # touch_probs 抓到的棒線快取，供演化池複用
THRESH = 0.5   # %
MAX_SILENT = 4  # 連續未觸發次數上限（4×5分≈20分）
BAND = 0.5     # 觸達預估的上下帶寬 %
CST = datetime.timezone(datetime.timedelta(hours=8))
now = datetime.datetime.now(CST)
nowts = now.timestamp()
nowms = int(nowts * 1000)


def curl(u):
    r = subprocess.run(["curl", "-sSL", "--doh-url", "https://1.1.1.1/dns-query",
                        "-m", "12", "-A", "Mozilla/5.0", u], capture_output=True, text=True)
    return r.stdout


# ── 宏觀背景：Fed 利率制度（FRED FEDFUNDS 月均，快取 24h）──────────────────
FEDC = os.path.join(M, "fed_ctx.json")


def fed_context():
    """回傳一行宏觀背景文字；任何失敗回空字串（不擋報告）。"""
    d = None
    try:
        d = json.load(open(FEDC))
        if time.time() - d.get("at", 0) >= 86400:
            d = None
    except Exception:
        d = None
    if d is None:
        try:
            # FRED edge 會斷自訂 UA 的 HTTP/2 連線，這裡用預設 UA＋http1.1
            r = subprocess.run(["curl", "-sS", "--http1.1", "--doh-url", "https://1.1.1.1/dns-query",
                                "-m", "25", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=FEDFUNDS"],
                               capture_output=True, text=True)
            txt = r.stdout
            if not txt or "," not in txt:
                raise RuntimeError("FRED empty")
            rows = [r2.split(",") for r2 in txt.splitlines()[1:]
                    if "," in r2 and r2.split(",")[1] != "."]
            vals = [(r[0], float(r[1])) for r in rows][-15:]
            ffr = vals[-1][1]
            d3 = ffr - vals[-4][1]
            regime = "升息循環" if d3 >= 0.10 else ("降息循環" if d3 <= -0.10 else "利率持平")
            start = None
            for i in range(len(vals) - 1, 0, -1):
                dl = vals[i][1] - vals[i - 1][1]
                if regime == "升息循環" and dl >= 0.10:
                    start = vals[i][0]
                    continue
                if regime == "降息循環" and dl <= -0.10:
                    start = vals[i][0]
                    continue
                if regime == "利率持平" and abs(dl) >= 0.10:
                    start = vals[i][0]
                    break
                if abs(dl) < 0.10:
                    continue
                break
            d = {"at": time.time(), "ffr": ffr, "regime": regime, "start": start}
            json.dump(d, open(FEDC, "w"))
        except Exception:
            try:
                d = json.load(open(FEDC))  # 斷網：退回過期快取
            except Exception:
                return ""
    if not d:
        return ""
    note = {"升息循環": "實證升息月BTC中位−3.8%%（2017–2026）",
            "降息循環": "降息≠多頭：高位尾聲降息歷史仍跌",
            "利率持平": "利率平台歷史最利BTC（月均+6.2%%）"}[d["regime"]]
    return "🏦 宏觀背景: Fed %s（FFR月均 %.2f%%、自 %s；月均滯後最新決議約1個月）｜%s" % (
        d["regime"], d["ffr"], d["start"] or "?", note % () if "%%" not in note else note.replace("%%", "%"))


def get_prices():
    try:
        j = json.loads(curl("https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,ethereum&vs_currencies=usd&include_24hr_change=true"))
        btc, eth = j["bitcoin"]["usd"], j["ethereum"]["usd"]
        b24, e24 = j["bitcoin"].get("usd_24h_change"), j["ethereum"].get("usd_24h_change")
        if btc and eth:
            return btc, eth, b24, e24
    except Exception:
        pass
    try:
        j = json.loads(curl('https://api.binance.com/api/v3/ticker/24hr?symbols=["BTCUSDT","ETHUSDT"]'))
        d = {x["symbol"]: x for x in j}
        return (float(d["BTCUSDT"]["lastPrice"]), float(d["ETHUSDT"]["lastPrice"]),
                float(d["BTCUSDT"]["priceChangePercent"]), float(d["ETHUSDT"]["priceChangePercent"]))
    except Exception:
        return None


def binance_range(sym):
    try:
        j = json.loads(curl("https://api.binance.com/api/v3/ticker/24hr?symbol=" + sym))
        return float(j["highPrice"]), float(j["lowPrice"])
    except Exception:
        return None, None


def klines(sym, interval, limit):
    try:
        k = json.loads(curl("https://api.binance.com/api/v3/klines?symbol=%s&interval=%s&limit=%d" % (sym, interval, limit)))
        return [float(x[4]) for x in k]  # 收盤序列（含當根未完成K）
    except Exception:
        return []


def klines_full(sym, interval, limit):
    try:
        return json.loads(curl("https://api.binance.com/api/v3/klines?symbol=%s&interval=%s&limit=%d" % (sym, interval, limit)))
    except Exception:
        return []


def klines_ms(sym, start_ms, end_ms):
    """1 分鐘 K 時間範圍擷取（自動分页）。"""
    out, cur = [], start_ms
    for _ in range(12):
        try:
            k = json.loads(curl("https://api.binance.com/api/v3/klines?symbol=%s&interval=1m&startTime=%d&endTime=%d&limit=1000" % (sym, cur, end_ms)))
        except Exception:
            break
        if not k:
            break
        out += k
        cur = int(k[-1][0]) + 60000
        if len(k) < 1000:
            break
    return out


def ma(vals, n):
    return sum(vals[-n:]) / n if len(vals) >= n else None


def first_touch(bars, base, band, horizon=60):
    """逐分鐘看 base±band% 先碰哪邊；同根K兩邊都碰以收盤歸屬。回傳 (up/dn/none, 觸發ms)。"""
    up_p, dn_p = base * (1 + band / 100.0), base * (1 - band / 100.0)
    for b in bars[:horizon]:
        hu, hd = float(b[2]) >= up_p, float(b[3]) <= dn_p
        if hu and hd:
            return ("up" if float(b[4]) >= base else "dn"), int(b[0])
        if hu:
            return "up", int(b[0])
        if hd:
            return "dn", int(b[0])
    return "none", None


def touch_probs(sym, band=BAND, minutes_back=2 * 1440):
    """近 2 日 1 分棒：任意時刻起 60 分鐘內 ±band% 先觸邊界的歷史頻率。"""
    end = nowms - 60000
    bars = klines_ms(sym, end - (minutes_back + 61) * 60000, end)
    if len(bars) < 700:
        return None
    TOUCHBARS[sym] = bars
    cnt = {"up": 0, "dn": 0, "none": 0}
    for i in range(len(bars) - 61):
        r, _ = first_touch(bars[i + 1:i + 61], float(bars[i][4]), band, 60)
        cnt[r] += 1
    n = sum(cnt.values())
    p = {k: 100.0 * v / n for k, v in cnt.items()}
    p["n"] = n
    return p


# 截止檢查
try:
    until = datetime.datetime.fromisoformat(open(UNTIL).read().strip())
    if now > until:
        raise SystemExit(0)
except FileNotFoundError:
    raise SystemExit(0)
except SystemExit:
    raise
except Exception:
    pass

p = get_prices()
if not p:
    print("⚠ 1206A 抓價失敗（CoinGecko/Binance 皆無回應）")
    raise SystemExit(0)
btc, eth, b24, e24 = p

hist = {}
try:
    hist = json.load(open(HIST))
except Exception:
    pass
hist = {k: v for k, v in hist.items() if nowts - float(k) <= 24.6 * 3600}
hist[str(int(nowts))] = [btc, eth]
json.dump(hist, open(HIST, "w"))

# ── 推送閘門 ──────────────────────────────────────────────
st = None
try:
    st = json.load(open(STATE))
except Exception:
    pass
reason = ""
gate_push = False
if st and st.get("btc") and st.get("eth"):
    db = 100.0 * (btc - st["btc"]) / st["btc"]
    de = 100.0 * (eth - st["eth"]) / st["eth"]
    base_desc = "BTC $%s／ETH $%s @%s" % (format(int(st["btc"]), ","), format(int(st["eth"]), ","), st.get("ts", "?"))
    # 推送觸發只看 BTC（Ed 12-11：預測/監控主體轉 BTC-only，ETH 降為參考值）
    if abs(db) >= THRESH:
        who = ["BTC %+.2f%%" % db]
        reason = "⚡ 觸發：BTC 現值超過上次報告基準（%s）的%.1f%%。基準改以本次價格重算差異。" % (base_desc, THRESH)
        json.dump({"btc": btc, "eth": eth, "ts": now.strftime("%m/%d %H:%M"), "skips": 0}, open(STATE, "w"))
        gate_push = True
    else:
        skips = int(st.get("skips", 0)) + 1
        if skips < MAX_SILENT:
            st["skips"] = skips
            json.dump(st, open(STATE, "w"))
            # 靜音 tick：不組報告，但仍要跑下方的預測檢核
        else:
            reason = "🕒 未達%.1f%%門檻，連續第%d次檢查定期回報（上次報告基準 %s；BTC %+.2f%%／ETH %+.2f%%）。基準未觸發不重設，維持 %s。" % (
                THRESH, skips, base_desc, db, de, base_desc)
            st["skips"] = 0  # 心跳僅重置計數；基準價與基準時間不變
            json.dump(st, open(STATE, "w"))
            gate_push = True
else:
    reason = "首次報告：建立基準價（之後 |Δ|≥%.1f%% 即推播並重設基準；未觸發則每4次檢查≈20分鐘回報一次，基準不重設）" % THRESH
    json.dump({"btc": btc, "eth": eth, "ts": now.strftime("%m/%d %H:%M"), "skips": 0}, open(STATE, "w"))
    gate_push = True

# ── 預測檢核（60 分鐘窗預估；每 5 分 tick 靜默核對，結果排隊搭下一班報告）───
CHKQ = os.path.join(M, "crypto_check_q.json")
STATS = os.path.join(M, "crypto_check_stats.json")
preds = []
try:
    preds = json.load(open(PRED))
except Exception:
    pass
zh = {"up": "先上觸+%.1f%%" % BAND, "dn": "先下觸-%.1f%%" % BAND, "none": "兩邊皆未觸"}
check_lines = []
try:
    check_lines = json.load(open(CHKQ))
except Exception:
    pass
try:
    stats = json.load(open(STATS))
except Exception:
    stats = {"hit": 0, "total": 0}
# ── 延長口徑（Ed 12-12）：開放樣本佇列，60分未觸者觸及才以方向結算 ──
EXTQ = os.path.join(M, "crypto_ext_q.json")
EXTLOG = os.path.join(M, "crypto_ext_log.jsonl")
EXTHEAD = os.path.join(M, "ext_head.json")  # 直式兩類頭（Ed 12-14：延長口徑獨立分布）
EVT8 = os.path.join(M, "crypto_8h_events.jsonl")  # 每筆結算事件（8小時區間績效用）
ST8 = os.path.join(M, "crypto_8h_state.json")
EXTHEAD_PY = os.path.expanduser("~/CryptoResearch/strategy/engine/ext_head.py")


def ext_head():
    """讀直2頭；超過 6 小時自動重算（失敗則用舊檔）。"""
    d = None
    try:
        d = json.load(open(EXTHEAD))
    except Exception:
        pass
    if d is None or nowts - int(d.get("ts_gen", 0)) > 6 * 3600:
        try:
            import subprocess
            subprocess.run([sys.executable, EXTHEAD_PY], timeout=180,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            d = json.load(open(EXTHEAD))
        except Exception:
            pass
    return d or {}


def ext_hit(e, algo="A2"):
    """延長口徑單筆命中：優先直接用2頭 pd2（12-14 起），舊紀錄退為三類正規化。"""
    pd2 = (e.get("pd2") or {}).get(algo)
    if pd2:
        return pd2 == e["dir"]
    pr = e.get("pr") or {}
    if not pr:
        return False
    return max(("up", "dn"), key=lambda k: pr.get(k, 0)) == e["dir"]


def evt8(trk, t, hit):
    try:
        with open(EVT8, "a") as f:
            f.write(json.dumps({"t": int(t), "trk": trk, "hit": 1 if hit else 0}) + "\n")
    except Exception:
        pass
try:
    extq = json.load(open(EXTQ))
except Exception:
    extq = []
ext_dirty = False
preds_dirty = False
for rec in preds:
    if rec.get("done"):
        continue
    res = rec.setdefault("res", {})
    mature = nowts >= rec["ts_num"] + 3660
    ready = True
    for name in rec["prices"]:
        if res.get(name):
            continue
        bars = klines_ms(name + "USDT", int(rec["ts_num"] * 1000) + 60000,
                         min(nowms, int(rec["ts_num"] * 1000) + 3660000))
        actual, tms = first_touch(bars, rec["prices"][name], BAND, 60)
        if actual == "none" and not mature:
            ready = False
            continue
        res[name] = [actual, tms or 0]
        preds_dirty = True
    if not ready:
        continue
    vl = ["✅ 1206A 預測檢核｜預估點 %s（60分鐘窗）實際走法 vs 預估機率" % rec["ts"]]
    parts = []
    for name in rec["probs"]:
        pr = rec["probs"][name]
        actual, tms = res[name]
        dom = max(("up", "dn", "none"), key=lambda k: pr[k])
        good = actual == dom
        stats["total"] += 1
        stats["hit"] += 1 if good else 0
        evt8("o", nowts, good)
        try:
            with open(EVALL, "a") as f:
                f.write(json.dumps({"t": rec["ts_num"], "sym": name,
                                    "pu": pr["up"], "pd": pr["dn"], "pn": pr["none"],
                                    "y": actual, "tm": tms or 0}) + "\n")
        except Exception:
            pass
        try:
            pp = (rec.get("pool") or {}).get(name)
            if pp:
                with open(POOLLOG, "a") as f:
                    f.write(json.dumps({"t": rec["ts_num"], "sym": name, "P": pp,
                                        "y": actual, "tm": tms or 0}) + "\n")
        except Exception:
            pass
        when = "（%s 觸發）" % datetime.datetime.fromtimestamp(tms / 1000, CST).strftime("%H:%M") if tms else ""
        parts.append("%s 預估 上先%.0f%%／下先%.0f%%／未觸%.0f%% → 實際%s%s %s" % (
            name, pr["up"], pr["dn"], pr["none"], zh[actual], when,
            "✓命中" if good else "✗未中（預估偏向%s）" % zh[dom]))
        if actual == "none":
            # 延長口徑（Ed 12-12）：60分未觸 → 掛開放，觸及才以方向結算
            pp2 = (rec.get("pool") or {}).get(name)
            extq.append({"t0": rec["ts_num"], "sym": name, "p0": rec["prices"][name],
                         "pr": dict(pr), "P": pp2 or {}})
            ext_dirty = True
    vl.append("；".join(parts))
    vl.append("原始口徑（60分鐘窗）累計命中率 %d/%d（%.0f%%）——以長期累積為準，單次不具統計意義" % (
        stats["hit"], stats["total"], 100.0 * stats["hit"] / stats["total"]))
    try:
        _exl = [json.loads(l) for l in open(EXTLOG)]
    except Exception:
        _exl = []
    _hx = sum(1 for e in _exl if ext_hit(e))
    vl.append("延長口徑單獨結算（60分未觸→最終觸及才定方向，與上列互不混計；12/14 起推播線改用直2頭獨立基準）：方向命中 %d/%d%s｜開放中 %d 筆" % (
        _hx, len(_exl), ("（%.0f%%）" % (100.0 * _hx / len(_exl))) if _exl else "", len(extq)))
    check_lines.append("\n".join(vl))
    rec["done"] = True
    preds_dirty = True
preds = [r for r in preds if nowts - r["ts_num"] < 6 * 3600]
json.dump(stats, open(STATS, "w"))
# ── 延長口徑掃描：開放樣本 vs 現價，觸及即結算方向（記錄超出美元） ──
EXTH = None
if btc and extq:
    EXTH = ext_head()
    keep = []
    for e in extq:
        p0 = e["p0"]
        d = ("up" if btc >= p0 * (1 + BAND / 100.0)
             else "dn" if btc <= p0 * (1 - BAND / 100.0) else None)
        closed = False
        if d:
            ov = (btc - p0 * (1 + BAND / 100.0)) if d == "up" else (p0 * (1 - BAND / 100.0) - btc)
            p2 = (EXTH or {}).get("P2") or {}
            pd2 = {k: ("up" if v[0] >= v[1] else "dn") for k, v in p2.items()}
            try:
                with open(EXTLOG, "a") as f:
                    f.write(json.dumps({"t0": e["t0"], "p0": p0, "tc": nowts, "dir": d,
                                        "ov_usd": round(ov, 1),
                                        "mins": round((nowts - e["t0"]) / 60.0),
                                        "pr": e["pr"], "P": e["P"],
                                        "P2": p2, "pd2": pd2}) + "\n")
                closed = True
                ext_dirty = True
                evt8("e", nowts, pd2.get("A2", "up") == d if pd2 else max(("up", "dn"), key=lambda k: e["pr"][k]) == d)
            except Exception:
                pass
        if not closed:
            keep.append(e)
    extq = keep
if ext_dirty:
    json.dump(extq, open(EXTQ, "w"))

# ── 組裝報告 ──────────────────────────────────────────────
def chg(idx, mins, cur):
    best = None
    for k, v in hist.items():
        age = nowts - float(k)
        if age >= mins * 60 and (best is None or age < best[0]):
            best = (age, v[idx])
    if best and best[1]:
        return 100.0 * (cur - best[1]) / best[1]
    return None


def arrow(x):
    if x is None:
        return "—"
    return ("↑" if x > 0 else "↓" if x < 0 else "→") + ("%+.2f%%" % x if abs(x) < 100 else "%+.0f%%" % x)


def verdict(chs):
    seen = [c for c in chs if c is not None]
    if not seen:
        return "資料累積中"
    up = sum(1 for c in seen if c > 0.05)
    dn = sum(1 for c in seen if c < -0.05)
    if up == len(seen) and len(seen) >= 3:
        return "動能全同向向上（慣性偏多）"
    if dn == len(seen) and len(seen) >= 3:
        return "動能全同向向下（慣性偏空）"
    if up > dn:
        return "短線偏多、週期間分歧"
    if dn > up:
        return "短線偏空、週期間分歧"
    return "橫盤分歧（無方向慣性）"


out_blocks = []
# ── 8 小時區間績效（Ed 12-14：兩軌各自累計，每 8 小時統計該窗內表現，窗結強制發一班）──
bid = int((nowts + 28800) // 28800)  # CST 00/08/16 窗號
if not os.path.exists(EVT8):  # 首次：由既有紀錄回填（原始＝EVALL 結算約 t+61 分；延長＝EXTLOG tc）
    try:
        with open(EVT8, "a") as f:
            try:
                for l in open(EVALL):
                    r = json.loads(l)
                    dom = "none"
                    pr = {k: r.get(k, 0) for k in ("pu", "pd", "pn")}
                    dom = max((("pu", "up"), ("pd", "dn"), ("pn", "none")), key=lambda k: pr[k[0]])[1]
                    f.write(json.dumps({"t": int(r["t"]) + 3660, "trk": "o",
                                        "hit": 1 if dom == r.get("y") else 0}) + "\n")
            except Exception:
                pass
            try:
                for l in open(EXTLOG):
                    e = json.loads(l)
                    f.write(json.dumps({"t": int(e["tc"]), "trk": "e", "hit": 1 if ext_hit(e) else 0}) + "\n")
            except Exception:
                pass
    except Exception:
        pass
st8 = {}
try:
    st8 = json.load(open(ST8))
except Exception:
    pass
block8 = None
if st8.get("bid") is None:
    st8["bid"] = bid
    json.dump(st8, open(ST8, "w"))
elif bid > st8["bid"]:
    tgt = bid - 1
    try:
        _evs = [json.loads(l) for l in open(EVT8)]
    except Exception:
        _evs = []
    sel = [e for e in _evs if int((e["t"] + 28800) // 28800) == tgt]
    _o = [e for e in sel if e["trk"] == "o"]
    _x = [e for e in sel if e["trk"] == "e"]

    def _s8(v):
        return "%d/%d（%.0f%%）" % (sum(e["hit"] for e in v), len(v),
                                   100.0 * sum(e["hit"] for e in v) / len(v)) if v else "結算 0 筆"
    ws = datetime.datetime.fromtimestamp(28800 * tgt - 28800, CST)
    we = datetime.datetime.fromtimestamp(28800 * tgt - 28800 + 28800, CST)
    block8 = "📊 8小時區間績效（%s–%s，依結算時間；兩軌基準各自獨立、互不混計）：\n原始口徑（三類）命中 %s｜延長口徑（直2頭）方向命中 %s\n（非投資建議）" % (
        ws.strftime("%m/%d %H:%M"), we.strftime("%H:%M"), _s8(_o), _s8(_x))
    st8["bid"] = bid
    json.dump(st8, open(ST8, "w"))
if gate_push:
    lines = ["🔁 1206A 加密貨幣｜%s" % now.strftime("%m/%d %H:%M"), reason]
    for name, cur, c24, idx, sym in (("BTC", btc, b24, 0, "BTCUSDT"),):
        c5, c60, c240 = chg(idx, 5, cur), chg(idx, 60, cur), chg(idx, 240, cur)
        hi, lo = binance_range(sym)
        rng = ""
        if hi and lo and hi > lo:
            pct = 100.0 * (cur - lo) / (hi - lo)
            rng = "｜24h區間 %.0f–%.0f 現值居%d%%位" % (lo, hi, pct)
        lines.append("%s $%s（5分 %s｜1時 %s｜4時 %s｜24時 %s）%s" % (
            name, format(int(cur), ","), arrow(c5), arrow(c60), arrow(c240), arrow(c24), rng))
        kb = klines_full(sym, "5m", 288)
        if kb:
            segs = []
            for lab, n, showp in (("10分", 2, False), ("1時", 12, True), ("4時", 48, True), ("24時", 288, True)):
                s = kb[-n:]
                h = max(float(b[2]) for b in s)
                l = min(float(b[3]) for b in s)
                pos = "(%d%%)" % (100.0 * (cur - l) / (h - l)) if h > l else ""
                segs.append("%s 高%s/低%s%s" % (lab, format(int(h), ","), format(int(l), ","), pos if showp else ""))
            lines.append("  區間高低(5分K) " + "｜".join(segs))
        k5 = klines(sym, "5m", 30)
        m3, m5, m10, m20 = ma(k5, 3), ma(k5, 5), ma(k5, 10), ma(k5, 20)
        if m3:
            align = "多頭排列" if (m5 and m20 and m3 > m5 > m20 and cur > m3) else \
                    "空頭排列" if (m5 and m20 and m3 < m5 < m20 and cur < m3) else "均線糾結/過渡"
            lines.append("  MA(5m棒) MA3 %s｜MA5 %s｜MA10 %s｜MA20 %s → %s" % (
                format(int(m3), ","), format(int(m5), ",") if m5 else "—",
                format(int(m10), ",") if m10 else "—",
                format(int(m20), ",") if m20 else "—", align))
        k1h = klines(sym, "1h", 25)
        h5, h20 = ma(k1h, 5), ma(k1h, 20)
        if h20:
            lines.append("  MA(1h棒) MA5 %s｜MA20 %s（現值%s MA20 %+.2f%%）" % (
                format(int(h5), ",") if h5 else "—", format(int(h20), ","),
                "上" if cur >= h20 else "下", 100.0 * (cur - h20) / h20))
        k1d = klines(sym, "1d", 25)
        d5, d10, d20 = ma(k1d, 5), ma(k1d, 10), ma(k1d, 20)
        if d5:
            above = sum(1 for m in (d5, d10, d20) if m and cur >= m)
            lines.append("  MA(日棒*) MA5 %s｜MA10 %s｜MA20 %s（現值站上%d/3條）" % (
                format(int(d5), ","),
                format(int(d10), ",") if d10 else "—",
                format(int(d20), ",") if d20 else "—", above))
        lines.append("  %s" % verdict([c5, c60, c240, c24]))
    try:
        j = json.loads(curl("https://api.binance.com/api/v3/ticker/24hr?symbol=ETHBTC"))
        lines.append("ETH/BTC %.4f（24時 %+.2f%%）— 參考值，不預測" % (float(j["lastPrice"]), float(j["priceChangePercent"])))
    except Exception:
        pass
    fed = fed_context()
    if fed:
        lines.append(fed)
    # 60 分鐘 ±0.5% 觸達預估（歷史頻率）＋登記待檢核
    probs, plines, poolprobs = {}, [], {}
    for name, cur, sym in (("BTC", btc, "BTCUSDT"),):
        tp = touch_probs(sym)
        if tp:
            pp = None
            if POOL is not None:
                try:
                    pp = POOL.predict(name, TOUCHBARS.get(sym))
                except Exception:
                    pp = None
            if pp:
                poolprobs[name] = pp
                a2 = pp.get("A2")
                if a2:  # Ed 12-12：推播預估改用池內 A2（shrink）；A1 降為池內對照
                    tp = {"up": a2[0] * 100.0, "dn": a2[1] * 100.0, "none": a2[2] * 100.0}
            probs[name] = tp
            plines.append("%s 上先%.0f%%／下先%.0f%%／兩邊未觸%.0f%%" % (name, tp["up"], tp["dn"], tp["none"]))
    if plines:
        lines.append("⏱ 未來60分鐘觸達預估（以本次現價為基準 ±0.5%，看先碰哪邊；演算法=A2 shrink：近2日頻率×0.85＋90日基準×0.15，非機率保證）：")
        lines.append("  " + "｜".join(plines))
        preds.append({"ts": now.strftime("%m/%d %H:%M"), "ts_num": nowts,
                      "prices": {"BTC": btc}, "probs": probs,
                      "pool": poolprobs, "done": False})
        preds = [r for r in preds if nowts - r["ts_num"] < 6 * 3600]
        json.dump(preds, open(PRED, "w"))
        preds_dirty = False
    lines.append("（動能＝變化%，全同向才給方向；日棒*含今日未完成K；均線源 Binance K線；非投資建議）")
    # 延長口徑累計（Ed 12-12：60分未觸→觸及才以方向結算）
    try:
        _ex = [json.loads(l) for l in open(EXTLOG)]
    except Exception:
        _ex = []
    if _ex or extq:
        _h = sum(1 for e in _ex if ext_hit(e))
        _E = EXTH or ext_head()
        _p2 = (_E.get("P2") or {}).get("A2")
        _rh = (_E.get("replay_hit2") or {}).get("A2")
        _pre = ""
        if _p2:
            _pre = "直2頭預估 上%.0f%%／下%.0f%%（方向%s）%s｜" % (
                _p2[0] * 100, _p2[1] * 100, "↑上" if _p2[0] >= _p2[1] else "↓下",
                ("90日回放命中%.0f%%（n=%d）" % (100.0 * _rh[0] / _rh[1], _rh[1])) if _rh and _rh[1] else "")
        _xt = "📐 延長口徑（60分未觸→最終觸及才定方向；獨立直2頭基準，與上行三類分布互不混計）：%s推播線方向命中 %d/%d%s｜開放中 %d 筆" % (
            _pre, _h, len(_ex), ("（%.0f%%）" % (100.0 * _h / len(_ex))) if _ex else "", len(extq))
        for _i, _l in enumerate(lines):
            if _l.startswith("⏱"):
                lines.insert(_i + 2, _xt)
                break
        else:
            lines.append(_xt)
    out_blocks.append("\n".join(lines))

if preds_dirty:
    json.dump(preds, open(PRED, "w"))
if gate_push and check_lines:
    out_blocks = check_lines + out_blocks  # 檢核結果搭下一班報告送達
    json.dump([], open(CHKQ, "w"))
else:
    json.dump(check_lines, open(CHKQ, "w"))
if block8:
    out_blocks.insert(0, block8)

if out_blocks:
    print("\n\n".join(out_blocks))
