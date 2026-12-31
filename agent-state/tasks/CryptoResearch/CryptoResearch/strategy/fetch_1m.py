#!/usr/bin/env python3
# 抓 Binance 1分棒 90 天（BTC/ETH）存 CSV，供離線回測快取
import subprocess, json, time, csv, sys

def curl(u):
    r = subprocess.run(["curl", "-sSL", "--doh-url", "https://1.1.1.1/dns-query",
                        "-m", "20", "-A", "Mozilla/5.0", u], capture_output=True, text=True)
    return r.stdout

for sym in ("BTCUSDT", "ETHUSDT"):
    rows, cur = [], int((time.time() - 271 * 86400) // 60 * 60 * 1000)
    while True:
        j = json.loads(curl(f"https://api.binance.com/api/v3/klines?symbol={sym}&interval=1m&startTime={cur}&limit=1500") or "[]")
        if not isinstance(j, list) or not j:
            break
        rows += [[k[0], k[1], k[2], k[3], k[4]] for k in j]
        cur = j[-1][0] + 1
        if cur > int(time.time() * 1000) - 120000:
            break
        time.sleep(0.08)
    p = f"/home/kevin/CryptoResearch/strategy/{sym.lower()}_1m.csv"
    with open(p, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["ms", "o", "h", "l", "c"]); w.writerows(rows)
    print(sym, "bars", len(rows), "->", p)
    if len(rows) < 100000:
        print("WARN: fewer than expected", file=sys.stderr)
