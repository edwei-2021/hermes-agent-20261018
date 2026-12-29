#!/usr/bin/env python3
"""跨出口同時性警報投遞 watcher（出口維度 B 案，Ed 12-28 定稿）。

egressd 在「同一桶的兩條出口 ≤900 秒內各自吃過 403/429」時寫一筆
cross_egress_alert 審計事件（判定與防洗版在 daemon 端，本腳本只投遞）。
本腳本掃審計檔尾的新警報列 → stdout 輸出訊息（tgwrap.sh 見非空才投
TG Home DM），投完記位元組游標去重。純腳本、不经模型。

範圍鐵律（Ed 12-28）：只屬本裝置（WSL/Ubuntu）——警報跟著裝置走，
永不跨台；手機軌是另一裝置、單一出口，不在本 watcher 管轄。
正常時零輸出＝零打擾。
"""
import json
import os
import sys
import time

AUDIT = os.environ.get("CEW_AUDIT") or os.path.expanduser(
    "~/.hermes/logs/egressd_audit.jsonl")
CURSOR = os.environ.get("CEW_CURSOR") or os.path.expanduser(
    "~/.hermes/data/cross_egress_watch.cursor.json")


def _load_cursor():
    try:
        with open(CURSOR, encoding="utf-8") as f:
            c = json.load(f)
        return int(c.get("ino", -1)), int(c.get("off", 0))
    except Exception:
        return -1, 0


def _save_cursor(ino, off):
    tmp = CURSOR + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"ino": ino, "off": off}, f)
    os.replace(tmp, CURSOR)


def _fmt_ts(w):
    return time.strftime("%H:%M:%S", time.localtime(w)) if w else "?"


def main():
    if not os.path.exists(AUDIT):
        # 本機正典路徑缺檔＝egressd 部署異常，要讓人看見
        print(f"【出口 watcher】審計檔不存在：{AUDIT}（egressd 未運行？）")
        return 0
    st = os.stat(AUDIT)
    ino_c, off = _load_cursor()
    if ino_c != st.st_ino or st.st_size < off:   # 檔被換過／截斷：從頭掃
        off = 0
    alerts = []
    with open(AUDIT, encoding="utf-8", errors="replace") as f:
        f.seek(off)
        while True:
            pos = f.tell()
            line = f.readline()
            if not line.endswith("\n"):           # 半截列：留待下輪
                f.seek(pos)
                break
            off = f.tell()
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if rec.get("event") == "cross_egress_alert":
                alerts.append(rec)
    _save_cursor(st.st_ino, off)
    for a in alerts:
        gap = ""
        if a.get("ts_a") and a.get("ts_b"):
            gap = f"，兩筆相差 {abs(a['ts_b'] - a['ts_a']):.0f} 秒"
        print("【跨出口同時中鎖】桶 {}：出口 {} 吃 {}（{}）、出口 {} 吃 {}（{}）"
              "，{} 秒窗內兩條都中標{}".format(
                  a.get("bucket", "?"),
                  a.get("egress_a", "?"), a.get("status_a", "?"),
                  _fmt_ts(a.get("ts_a")),
                  a.get("egress_b", "?"), a.get("status_b", "?"),
                  _fmt_ts(a.get("ts_b")),
                  int(a.get("window_s", 900) or 900), gap))
        print("板凳是 IP 層、各出口已自己蹲好（不連坐）；兩條同中＝站方打"
              "行為/UA 層，板凳擋不住，請人工覆核近期請求特徵。"
              "（本警報屬本機 WSL 裝置；手機出口為另一裝置、不受影響）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
