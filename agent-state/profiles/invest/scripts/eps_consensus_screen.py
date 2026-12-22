#!/usr/bin/env python3
# 台股 EPS 動能 × 分析師共識 篩選
# 股票池: ghbt 11月成交值 Top130 → 每檔抓 (a) FinMind 逐季EPS(近期動能) (b) Yahoo 0y/+1y 共識
import json, sqlite3, subprocess, time, sys

DB = "/home/kevin/.hermes/profiles/invest/data/market_data.db"
OUT = "/home/kevin/.hermes/profiles/invest/cache/scratch/eps_screen_result.json"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"

def curl(url, cookie=False):
    cmd = ["curl", "-sSL", "--doh-url", "https://1.1.1.1/dns-query", "-m", "25", "-A", UA]
    if cookie:
        cmd += ["-b", CK]
    cmd.append(url)
    for attempt in range(2):
        r = subprocess.run(cmd, capture_output=True, text=True)
        try:
            return json.loads(r.stdout)
        except Exception:
            time.sleep(1.5)
    return None

c = sqlite3.connect(DB)
# 1) 股票池
liq = c.execute("""select symbol, sum(close*volume_shares)/1e8 amt
    from ghbt_daily_prices where trade_date>='2026-11-01' and close is not null and volume_shares>0
      and symbol glob '[0-9]*'
    group by symbol order by amt desc limit 130""").fetchall()
mkt = dict(c.execute("select symbol, market from ghbt_eps_observations where fiscal_year=2026 and quarter=3").fetchall())
ytd = dict(c.execute("""select symbol, eps_ytd from ghbt_eps_observations
    where fiscal_year=2026 and quarter=3 and observed_on=(select max(observed_on) from ghbt_eps_observations)""").fetchall())

# 2) Yahoo crumb（cookie 檔放 scratch，/tmp 不穩）
CK = OUT.replace("eps_screen_result.json", "yck.txt")
subprocess.run(["curl","-sSL","--doh-url","https://1.1.1.1/dns-query","-m","20","-c",CK,"-A",UA,"https://fc.yahoo.com","-o","/dev/null"])
cr = subprocess.run(["curl","-sSL","--doh-url","https://1.1.1.1/dns-query","-m","20","-b",CK,"-A",UA,
                     "https://query1.finance.yahoo.com/v1/test/getcrumb"], capture_output=True, text=True).stdout.strip()
print("crumb ok:", bool(cr), file=sys.stderr)

import os
rows = json.load(open(OUT)) if os.path.exists(OUT) else []
done = {r["sym"] for r in rows}
rows = [r for r in rows if r["sym"] in {s for s, _ in liq}]
done = {r["sym"] for r in rows}
for i, (sym, amt) in enumerate(liq):
    if sym in done:
        continue
    rec = {"sym": sym, "amt_11月億": round(amt, 1), "name": None,
           "eps_ytd26": ytd.get(sym)}
    # a) FinMind 逐季EPS
    d = curl("https://api.finmindtrade.com/api/v4/data?dataset=TaiwanStockFinancialStatements&data_id=%s&start_date=2025-01-01" % sym)
    if d and d.get("data"):
        rec["name"] = None
        eps = {}
        for x in d["data"]:
            if x["type"] == "EPS":
                eps[x["date"]] = x["value"]
        def cum(year):
            vals = [eps.get("%s-%s-31" % (year, m)) or eps.get("%s-%s-30" % (year, m)) for m in ("03", "06", "09")]
            return sum(v for v in vals if v is not None), sum(1 for v in vals if v is not None)
        c26, n26 = cum("2026"); c25, n25 = cum("2025")
        if n26 >= 2 and n25 == 3 and c25 > 0 and n26 == n25:
            rec["cum_yoy"] = round((c26 / c25 - 1) * 100, 1)
        q26 = eps.get("2026-09-30"); q25 = eps.get("2025-09-30")
        if q26 is not None and q25 and q25 > 0:
            rec["q3_yoy"] = round((q26 / q25 - 1) * 100, 1)
        if c26: rec["eps_ytd26_fmd"] = round(c26, 2)
    # b) Yahoo 共識
    m = ".TW" if mkt.get(sym) == "TWSE" else ".TWO"
    d = curl("https://query1.finance.yahoo.com/v10/finance/quoteSummary/%s%s?modules=earningsTrend%%2Cprice%%2CdefaultKeyStatistics&crumb=%s" % (sym, m, cr), cookie=True)
    try:
        q = d["quoteSummary"]["result"][0]
        rec["name"] = q["price"].get("shortName")
        rec["price"] = q["price"].get("regularMarketPrice", {}).get("raw")
        rec["teps"] = q.get("defaultKeyStatistics", {}).get("trailingEps", {}).get("raw")
        for t in q["earningsTrend"]["trend"]:
            p = t["period"]
            if p in ("0y", "+1y"):
                e = t.get("earningsEstimate", {})
                rec[p + "_eps"] = (e.get("avg") or {}).get("raw")
                rec[p + "_n"] = (e.get("numberOfAnalysts") or {}).get("raw")
                rec[p + "_g"] = round(((e.get("growth") or {}).get("raw") or 0) * 100, 1)
                if p == "0y":
                    et = t.get("epsTrend", {})
                    curv, d30 = (et.get("current") or {}).get("raw"), (et.get("30daysAgo") or {}).get("raw")
                    if curv and d30:
                        rec["rev30d"] = round((curv / d30 - 1) * 100, 1)
    except Exception:
        pass
    rows.append(rec)
    if (i + 1) % 20 == 0:
        print("done", i + 1, file=sys.stderr)
        json.dump(rows, open(OUT, "w"), ensure_ascii=False)
    time.sleep(0.35)

json.dump(rows, open(OUT, "w"), ensure_ascii=False)
print("TOTAL", len(rows), file=sys.stderr)
