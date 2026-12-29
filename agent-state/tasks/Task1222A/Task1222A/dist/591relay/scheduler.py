#!/data/data/com.termux/files/usr/bin/python3
# scheduler.py — 常駐每日排程（不依賴 runit/cron，Android 上更穩）
# 生命期＝Termux 程序生命期；~/.termux/boot 開機自啟＋喚鎖保證存活。
import datetime
import os
import subprocess
import time

D = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(D, "out", "cron.log")
HH, MM = 2, 30  # 每日觸發時間


def main():
    os.makedirs(os.path.join(D, "out"), exist_ok=True)
    while True:
        now = datetime.datetime.now()
        tgt = now.replace(hour=HH, minute=MM, second=0, microsecond=0)
        if now >= tgt:
            tgt += datetime.timedelta(days=1)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"[{now:%m-%d %H:%M:%S}] scheduler 下次觸發 {tgt:%m-%d %H:%M}\n")
        time.sleep((tgt - now).total_seconds())
        with open(LOG, "a", encoding="utf-8") as f:
            subprocess.call(["bash", os.path.join(D, "run.sh"), "sched"],
                            stdout=f, stderr=subprocess.STDOUT)


if __name__ == "__main__":
    main()
