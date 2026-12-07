#!/usr/bin/env python3
# 分時量能存檔（多檔，讀 track_config.json → stocks）：抓 Yahoo 5 日 1 分鐘 K 棒，
# 按日寫 macro/track_minutes_<code>_<日期>.csv。每日 13:40 排程；stdout 空＝不推播。
import subprocess, json, os, csv, datetime

HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HOME, "macro")
CFG = json.load(open(os.path.join(OUT, "track_config.json")))
CST = datetime.timezone(datetime.timedelta(hours=8))

for s in CFG["stocks"]:
    u = "https://query1.finance.yahoo.com/v8/finance/chart/%s?range=5d&interval=1m" % s["yahoo"]
    r = subprocess.run(["curl", "-sS", "--doh-url", "https://1.1.1.1/dns-query", "-m", "25", "-A", "Mozilla/5.0", u], capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)["chart"]["result"][0]
    except Exception:
        continue
    ts = d["timestamp"]
    qd = d["indicators"]["quote"][0]
    by_day = {}
    for t, o, h, l, c, v in zip(ts, qd["open"], qd["high"], qd["low"], qd["close"], qd["volume"]):
        if not v or not c:
            continue
        dt = datetime.datetime.fromtimestamp(t, CST)
        by_day.setdefault(dt.strftime("%Y-%m-%d"), []).append((dt.strftime("%H:%M"), round(o, 2), round(h, 2), round(l, 2), round(c, 2), v))
    for day, rows in by_day.items():
        p = os.path.join(OUT, "track_minutes_%s_%s.csv" % (s["code"], day))
        with open(p, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["time", "open", "high", "low", "close", "volume_shares"])
            w.writerows(rows)
# stdout 空，不推播
