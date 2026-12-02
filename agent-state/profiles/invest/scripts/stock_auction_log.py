#!/usr/bin/env python3
"""收盤競價模擬撮合記錄器（track_config.json 決定股票）：13:24–13:31 每 15 秒存一筆 MIS 原始 JSON。
由 cron 於平日 13:24 觸發（no_agent）。輸出寫 macro/track_auctionlog_<code>_<date>.jsonl，
stdout 保持空（不推播）。
"""
import datetime, json, os, subprocess, time

HOME = os.path.expanduser("~/.hermes/profiles/invest")
OUT = os.path.join(HOME, "macro")
CFG = json.load(open(os.path.join(OUT, "track_config.json")))
URL = ("https://mis.twse.com.tw/stock/api/getStockInfo.jsp"
       "?ex_ch=%s_%s.tw&json=1&delay=0" % (CFG.get("ex", "tse"), CFG["code"]))
HDR = ["-A", "Mozilla/5.0",
       "-H", "Referer: https://mis.twse.com.tw/stock/fibest.jsp"]


def fetch():
    r = subprocess.run(
        ["curl", "-sSL", "--doh-url", "https://1.1.1.1/dns-query", "-m", "10"]
        + HDR + [URL], capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except Exception:
        return None


def main():
    now = datetime.datetime.now()
    path = os.path.join(OUT, "track_auctionlog_%s_%s.jsonl" % (CFG["code"], now.date().isoformat()))
    end = now.replace(hour=13, minute=31, second=0, microsecond=0)
    while datetime.datetime.now() < end:
        snap = {"log_time": datetime.datetime.now().isoformat(timespec="seconds"),
                "raw": fetch()}
        with open(path, "a") as f:
            f.write(json.dumps(snap, ensure_ascii=False) + "\n")
        time.sleep(15)


if __name__ == "__main__":
    main()
