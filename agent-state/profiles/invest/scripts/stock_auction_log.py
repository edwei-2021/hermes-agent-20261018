#!/usr/bin/env python3
"""收盤競價模擬撮合記錄器（多檔，讀 track_config.json → stocks）：
13:24–13:31 每 15 秒逐檔存一筆 MIS 原始 JSON。由 cron 於平日 13:24 觸發（no_agent）。
輸出寫 macro/track_auctionlog_<date>.jsonl（每行含 code），stdout 保持空（不推播）。
"""
import datetime, json, os, subprocess, time

HOME = os.path.expanduser("~/.hermes/profiles/invest")
OUT = os.path.join(HOME, "macro")
CFG = json.load(open(os.path.join(OUT, "track_config.json")))
HDR = ["-A", "Mozilla/5.0",
       "-H", "Referer: https://mis.twse.com.tw/stock/fibest.jsp"]


def fetch(code, ex):
    url = ("https://mis.twse.com.tw/stock/api/getStockInfo.jsp"
           "?ex_ch=%s_%s.tw&json=1&delay=0" % (ex, code))
    r = subprocess.run(
        ["curl", "-sSL", "--doh-url", "https://1.1.1.1/dns-query", "-m", "10"]
        + HDR + [url], capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except Exception:
        return None


def main():
    now = datetime.datetime.now()
    path = os.path.join(OUT, "track_auctionlog_%s.jsonl" % now.date().isoformat())
    end = now.replace(hour=13, minute=31, second=0, microsecond=0)
    while datetime.datetime.now() < end:
        for s in CFG["stocks"]:
            snap = {"log_time": datetime.datetime.now().isoformat(timespec="seconds"),
                    "code": s["code"], "raw": fetch(s["code"], s.get("ex", "tse"))}
            with open(path, "a") as f:
                f.write(json.dumps(snap, ensure_ascii=False) + "\n")
        time.sleep(15)


if __name__ == "__main__":
    main()
