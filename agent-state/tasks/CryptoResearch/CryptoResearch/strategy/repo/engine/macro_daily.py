#!/usr/bin/env python3
"""宏觀/流動性日級資料層 v2（沿用 Ed Finicator 面板的公開端點，多來源備援）。
輸出 ~/CryptoResearch/strategy/data/macro_daily.csv（日期 index 寬表）。
規則：只准更新禁刪；本次抓不到的欄保留舊值、新欄留白，下次自動重抓。
僅 stdlib。來源：DefiLlama(穩定幣)、CBOE(VIX)、財政部XML(殖利率/實質利率)、
NY Fed API(SOFR/EFFR/WALCL/RESERVES)、Yahoo chart(DXY_ICE/HYG/LQD)、
FRED(HY/IG OAS、DXY_BROAD、NFCI、M2、RRP——本機對 FRED 偶發封鎖，通了自動補)。"""
import subprocess, csv, json, io, os, re, datetime, time

D = os.path.expanduser("~/CryptoResearch/strategy/data")
os.makedirs(D, exist_ok=True)
OUT = os.path.join(D, "macro_daily.csv")
SINCE = "2024-06-01"
UA = "Mozilla/5.0 (X11; Linux x86_64)"

COLS = ["VIX", "HY_OAS", "IG_OAS", "HY_LQD_RATIO", "REAL10Y", "BEI10Y",
        "CURVE10Y2Y", "D10Y", "DXY_BROAD", "DXY_ICE", "SOFR", "EFFR", "RRP",
        "FED_BAL", "RESERVES", "NFCI", "M2", "STABLE_BIL"]


def curl(url, timeout=30, extra=()):
    r = subprocess.run(["curl", "-sL", "-m", str(timeout), "-A", UA, *extra, url],
                       capture_output=True, text=True)
    return r.stdout if r.returncode == 0 and r.stdout else ""


def _list_of_dicts(j):
    """遞迴找第一個「dict 組成的 list」（NY Fed 各端點巢狀層級不一）。"""
    if isinstance(j, list) and j and isinstance(j[0], dict):
        return j
    if isinstance(j, dict):
        for v in j.values():
            got = _list_of_dicts(v)
            if got:
                return got
    return None


def fred(sid, tries=2):
    for _ in range(tries):
        raw = curl("https://fred.stlouisfed.org/graph/fredgraph.csv?id=%s&cosd=%s" % (sid, SINCE),
                   timeout=25, extra=("--http1.1",))
        if raw and raw.split("\n", 1)[0].lower().startswith(("observation_date", "date")):
            out = {}
            rd = csv.reader(io.StringIO(raw))
            hdr = next(rd)
            dcol = 0 if hdr[0].lower() in ("observation_date", "date") else 1
            for row in rd:
                if len(row) > 1:
                    v = row[1 - dcol].strip()
                    if v and v != ".":
                        try:
                            out[row[dcol]] = float(v)
                        except ValueError:
                            pass
            return out
        time.sleep(2)
    return {}


def cboe_vix():
    raw = curl("https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv", timeout=60)
    out = {}
    for row in csv.DictReader(io.StringIO(raw)):
        try:
            d = datetime.datetime.strptime(row["DATE"], "%m/%d/%Y").strftime("%Y-%m-%d")
            if d >= SINCE:
                out[d] = float(row["CLOSE"])
        except Exception:
            pass
    return out


def stablecoins():
    raw = curl("https://stablecoins.llama.fi/stablecoincharts/all", timeout=60)
    out = {}
    try:
        for a in json.loads(raw):
            ds = datetime.datetime.utcfromtimestamp(int(a["date"])).strftime("%Y-%m-%d")
            v = (a.get("totalCirculatingUSD") or {}).get("peggedUSD")
            if v and ds >= SINCE:
                out[ds] = float(v) / 1e9
    except Exception:
        pass
    return out


def _xmlfield(block, name):
    m = re.search(r"<[a-zA-Z0-9]+:%s[^>]*>([^<]*)<" % name, block)
    return m.group(1) if m else None


def treasury(feed, want):
    """want: {XML欄位: 輸出欄名}；逐月抓。另算 BEI10Y=DGS10−TIPS10、CURVE10Y2Y。"""
    out = {v: {} for v in want.values()}
    y, m = int(SINCE[:4]), int(SINCE[5:7])
    now = datetime.date.today()
    while (y, m) <= (now.year, now.month):
        raw = curl("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml"
                   "?data=%s&field_tdr_date_value_month=%04d%02d" % (feed, y, m), timeout=30)
        for blk in raw.split("<entry>")[1:]:
            dm = re.search(r"<[a-zA-Z0-9]+:NEW_DATE[^>]*>([0-9\-]+)", blk)
            if not dm:
                continue
            d = dm.group(1)
            for k, v in want.items():
                fv = _xmlfield(blk, k)
                try:
                    if fv:
                        out[v][d] = float(fv)
                except ValueError:
                    pass
        m += 1
        if m > 12:
            y, m = y + 1, 1
    return out


def nyfed(path, n=800):
    raw = curl("https://markets.newyorkfed.org/api/%s/last/%d.json" % (path, n), timeout=30)
    out = {}
    try:
        items = _list_of_dicts(json.loads(raw)) or []
        for it in items:
            d = None
            for dk in ("effectiveDate", "periodEndingDate", "tradeDate", "date"):
                if it.get(dk):
                    d = str(it[dk])[:10]
                    break
            v = None
            for vk in ("percentRate", "amountInMillions", "amountInBillions"):
                if it.get(vk) is not None:
                    v = it[vk]
                    break
            if d and v is not None:
                try:
                    out[d] = float(v)
                except ValueError:
                    pass
    except Exception:
        pass
    return out


def yahoo(sym, rng="2y"):
    raw = curl("https://query1.finance.yahoo.com/v8/finance/chart/%s?range=%s&interval=1d" % (sym, rng), timeout=30)
    out = {}
    try:
        r = json.loads(raw)["chart"]["result"][0]
        ts = r["timestamp"]
        cl = r["indicators"]["quote"][0]["close"]
        for t, c in zip(ts, cl):
            if c is not None:
                d = datetime.datetime.utcfromtimestamp(t).strftime("%Y-%m-%d")
                if d >= SINCE:
                    out[d] = float(c)
    except Exception:
        pass
    return out


def main():
    cols = {}
    cols["VIX"] = cboe_vix()
    nom = treasury("daily_treasury_yield_curve", {"BC_10YEAR": "D10Y", "BC_2YEAR": "D2Y"})
    rea = treasury("daily_treasury_real_yield_curve", {"TC_10YEAR": "REAL10Y", "BC_10YEAR": "REAL10Y", "H10": "REAL10Y"})
    cols.update(nom)
    cols.update(rea)
    cols["BEI10Y"] = {d: nom["D10Y"][d] - rea["REAL10Y"][d] for d in nom.get("D10Y", {}) if d in rea.get("REAL10Y", {})}
    cols["CURVE10Y2Y"] = {d: nom["D10Y"][d] - nom["D2Y"][d] for d in nom.get("D10Y", {}) if d in nom.get("D2Y", {})}
    cols["SOFR"] = nyfed("rates/secured/sofr")
    cols["EFFR"] = nyfed("rates/unsecured/effr")
    cols["FED_BAL"] = fred("WALCL")
    cols["RESERVES"] = fred("WRESBAL")
    cols["DXY_ICE"] = yahoo("DX-Y.NYB")
    hyg, lqd = yahoo("HYG"), yahoo("LQD")
    cols["HY_LQD_RATIO"] = {d: hyg[d] / lqd[d] for d in hyg if d in lqd}
    cols["HY_OAS"] = fred("BAMLH0A0HYM2")
    cols["IG_OAS"] = fred("BAMLC0A0CM")
    cols["DXY_BROAD"] = fred("DTWEXBGS")
    cols["NFCI"] = fred("NFCI")
    cols["M2"] = fred("M2SL")
    cols["RRP"] = fred("RRPONTSYD")
    cols["STABLE_BIL"] = stablecoins()

    old = {}
    if os.path.exists(OUT):
        with open(OUT) as f:
            for row in csv.DictReader(f):
                old[row["date"]] = row
    dates = sorted(set().union(*[set(c) for c in cols.values() if c], set(old)))
    tmp = OUT + ".tmp"
    with open(tmp, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date"] + COLS)
        for dt in dates:
            row = [dt]
            for n in COLS:
                v = (cols.get(n) or {}).get(dt)
                if v is None and dt in old and (old[dt].get(n) or "") != "":
                    v = old[dt][n]
                row.append("" if v is None else v)
            w.writerow(row)
    os.replace(tmp, OUT)
    fresh = ", ".join("%s=%d" % (n, len(c)) for n, c in sorted(cols.items()) if c)
    miss = ", ".join(n for n, c in sorted(cols.items()) if not c)
    print("MACRO_OK rows=%d cols=%d" % (len(dates), len(COLS)))
    print("FRESH:", fresh if fresh else "無")
    print("MISSING(下次自動重試):", miss if miss else "無")

if __name__ == "__main__":
    main()
