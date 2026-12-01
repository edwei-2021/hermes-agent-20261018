#!/usr/bin/env python3
# 1201A 每日任務：回測用歷史交易數據資料庫
# SQLite: data/market_data.db
#   bars      — Yahoo Finance K棒 (1m/5m/15m/1h/1d)，含台股個股、美股、指數、美股期貨、TWDR匯率
#   fut_daily — 期貨局 TX 等台指期貨日行情 OHLC/結算價/未平倉（OpenAPI 每日最新＋舊HTML端點回補）
# 用法: market_db.py backfill | sync | status
import calendar, json, os, re, sqlite3, subprocess, sys, time, datetime

BASE = os.path.expanduser("~/.hermes/profiles/invest")
DB   = os.path.join(BASE, "data", "market_data.db")

TW_STOCKS = ["2379.TW","2330.TW","2408.TW","3324.TWO","6442.TW"]
TPROXY    = ["006208.TW"]            # 櫃買指數以 006208(TPEx50 ETF) 為代理（Yahoo無^TPEX）
US        = ["TSM","AAPL","MRVL","ONDS","RCAT","SMR","SKHY","AGLT","OKLO","TLT"]
IDX       = ["^TWII","^GSPC","^NDX","^DJI","^VIX","TWD=X"]
USFUT     = ["ES=F","NQ=F","YM=F"]
SYMS      = TW_STOCKS + TPROXY + US + IDX + USFUT
FUT_CODES = ("TX","MTX","TMX","TXS")  # fut_daily 保存的期貨商品（其餘商品也在檔內，全存）

# tier: (yahoo interval, backfill range, sync range)
TIERS = [("1m","1m","7d","7d"),
         ("5m","5m","60d","30d"),
         ("15m","15m","60d","60d"),
         ("1h","60m","730d","30d"),
         ("1d","1d","5y","2mo")]

def curl(url, tries=3, timeout=25):
    for i in range(tries):
        r = subprocess.run(["curl","-sS","-L","--doh-url","https://1.1.1.1/dns-query",
                            "-m",str(timeout),"-A","Mozilla/5.0","-H","Accept: application/json",url],
                           capture_output=True, text=True)
        if r.returncode==0 and r.stdout.strip():
            return r.stdout
        time.sleep(1.5*(i+1))
    return ""

def db():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    c = sqlite3.connect(DB)
    c.execute("""CREATE TABLE IF NOT EXISTS bars(symbol TEXT,interval TEXT,ts INTEGER,dt TEXT,
                 open REAL,high REAL,low REAL,close REAL,volume REAL,
                 PRIMARY KEY(symbol,interval,ts))""")
    c.execute("""CREATE TABLE IF NOT EXISTS fut_daily(date TEXT,contract TEXT,expiry TEXT,session TEXT,
                 open REAL,high REAL,low REAL,last REAL,change REAL,chg_pct REAL,volume INTEGER,
                 settlement REAL,open_interest INTEGER,best_bid REAL,best_ask REAL,
                 PRIMARY KEY(date,contract,expiry,session))""")
    c.execute("CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v TEXT)")
    return c

def yahoo_bars(sym, interval, rng):
    import urllib.parse
    enc = urllib.parse.quote(sym, safe="")
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{enc}?interval={interval}&range={rng}"
    raw = curl(url)
    if not raw: return []
    try:
        res = json.loads(raw)["chart"]["result"][0]
    except Exception:
        return []
    ts  = res.get("timestamp") or []
    q   = res["indicators"]["quote"][0]
    out = []
    for i,t in enumerate(ts):
        if q["close"][i] is None: continue
        dt = datetime.datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M")
        out.append((sym, interval, t, dt, q["open"][i], q["high"][i], q["low"][i],
                    q["close"][i], q["volume"][i] or 0))
    return out

def sync_bars(conn, mode):
    n=0; fails=[]
    for sym in SYMS:
        for tag, yi, br, sr in TIERS:
            rng = br if mode=="backfill" else sr
            rows = yahoo_bars(sym, yi, rng)
            if not rows: fails.append(f"{sym}:{tag}")
            else:
                conn.executemany("INSERT OR REPLACE INTO bars VALUES(?,?,?,?,?,?,?,?,?)", rows)
                n += len(rows)
            time.sleep(0.25)
    conn.commit()
    return n, fails

def fut_latest(conn):
    raw = curl("https://openapi.taifex.com.tw/v1/DailyMarketReportFut")
    if not raw: return -1
    try: recs = json.loads(raw)
    except Exception: return -1
    n=0
    for r in recs:
        d=r.get("Date","")
        if len(d)==8: d=f"{d[0:4]}-{d[4:6]}-{d[6:8]}"
        def f(key):
            v=r.get(key,"")
            try: return float(v)
            except: return None
        def i(key):
            v=r.get(key,"")
            try: return int(float(v))
            except: return None
        conn.execute("INSERT OR REPLACE INTO fut_daily VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (d, r.get("Contract"), r.get("ContractMonth(Week)"), r.get("TradingSession"),
             f("Open"), f("High"), f("Low"), f("Last"), f("Change"),
             float(str(r.get("%","")).replace("%","")) if str(r.get("%","")).replace("%","").replace(".","").replace("-","").isdigit() else None,
             i("Volume"), f("SettlementPrice"), i("OpenInterest"), f("BestBid"), f("BestAsk")))
        n+=1
    conn.commit()
    return n

def fut_backfill_day(conn, roc_date):  # roc_date like 115/11/27
    import urllib.parse
    url = ("https://www.taifex.com.tw/cht/3/futDailyMarketReport?date="
           + urllib.parse.quote(roc_date) + "&category=0&l=zh-tw")
    html = curl(url, tries=2, timeout=30)
    if not html or "TX" not in html: return 0
    y,m,d_ = roc_date.split("/")
    iso = f"{int(y)+1911:04d}-{int(m):02d}-{int(d_):02d}"
    rows=0
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", html, re.S):
        cells=[re.sub(r"<[^>]+>","",c).replace("&nbsp;","").strip().replace(",","") for c in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
        if len(cells)>=13 and cells[0] in ("TX","MTX","TMX","TXS","MXF","TXF"):
            def f(x):
                try: return float(x)
                except: return None
            conn.execute("INSERT OR REPLACE INTO fut_daily VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (iso, cells[0], cells[1], "", f(cells[2]), f(cells[3]), f(cells[4]), f(cells[5]),
                 f(cells[6]), f(cells[7].replace("%","")), f(cells[8]) and int(cells[8]), f(cells[9]),
                 f(cells[10]) and int(cells[10]), f(cells[11]), f(cells[12])))
            rows+=1
    conn.commit()
    return rows

def fut_backfill(conn, year, month):
    # 2026-12-01 驗證：期貨局舊 HTML 端點忽略 date 參數（任何日期都回傳最新值），
    # OpenAPI 亦無參數化歷史查詢 → 免費來源無法回補期貨歷史，停用此函式。
    print("fut_backfill 停用：期貨局免費端點忽略 date 參數，歷史期貨日線不可回補（僅能每日累計）")
    return 0, 0

def status(conn):
    print("DB:", DB, "%.1f MB"%(os.path.getsize(DB)/1e6) if os.path.exists(DB) else "?")
    for sym, iv, n in conn.execute("SELECT symbol,interval,COUNT(*) FROM bars GROUP BY symbol,interval ORDER BY symbol,interval"):
        pass  # compact below
    cur = conn.execute("SELECT symbol, "
        "SUM(interval='1m'),SUM(interval='5m'),SUM(interval='15m'),SUM(interval='1h'),SUM(interval='1d') "
        "FROM bars GROUP BY symbol ORDER BY symbol")
    print("symbol        1m     5m     15m    1h     1d")
    for r in cur:
        print("%-12s %6s %6s %6s %6s %6s"%tuple(str(x or 0) for x in r))
    tot = conn.execute("SELECT COUNT(*) FROM bars").fetchone()[0]
    f1 = conn.execute("SELECT MIN(date),MAX(date),COUNT(*) FROM fut_daily").fetchone()
    print("bars total:", tot, "| fut_daily:", f1)
    rng = conn.execute("SELECT MIN(dt),MAX(dt) FROM bars WHERE interval='1m'").fetchone()
    print("1m range:", rng)

def main():
    mode = sys.argv[1] if len(sys.argv)>1 else "sync"
    conn = db()
    if mode=="backfill":
        n, fails = sync_bars(conn, "backfill")
        print(f"yahoo bars upserted: {n}, fails: {fails or '無'}")
        k = fut_latest(conn); print("fut_latest records:", k)
        # 期貨 HTML 回補：當年 1 月至今
        today = datetime.date.today()
        for mth in range(1, today.month+1):
            d,r = fut_backfill(conn, today.year, mth)
            print(f"taifex backfill {today.year}/{mth:02d}: {d} 日 {r} 筆")
    elif mode=="sync":
        n, fails = sync_bars(conn, "sync")
        k = fut_latest(conn)
        print(f"sync bars: {n}, fails: {fails or '無'}, fut_latest: {k}")
    elif mode=="status":
        status(conn)
    elif mode=="futbackfill":  # python3 market_db.py futbackfill 2026 12
        d,r = fut_backfill(conn, int(sys.argv[2]), int(sys.argv[3]))
        print(f"taifex {sys.argv[2]}/{sys.argv[3]}: {d} 日 {r} 筆")

if __name__=="__main__":
    main()
