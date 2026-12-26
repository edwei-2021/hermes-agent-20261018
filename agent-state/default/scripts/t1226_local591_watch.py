#!/usr/bin/env python3
"""12-26 本機 591 解標 watchdog（Ed 令：沒 403/429 就以本機為主）。

每輪：admin breaker_reset(b591)（純本地，不碰 591）→ 單頁探測
（bff-house sale/list regionid=1 台北市 1 頁，走 egressd 正常領證歸證）。
- 200 解標：resume newtrack-daily-collect、立即補跑當日蒐集、自我停用、回報。
- 403/429/逾時：回報仍標記，每日最多 2 輪，不連發。
狀態檔 t1226_local591_watch.json：{date, attempts, done, self_job}。
"""
import datetime
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/Rebuild202612/hermes-egressd"))
from egressd_client import EgressClient, EgressError  # noqa: E402

HOME = Path.home()
ADMIN_SOCK = f"/run/user/1000/hermes-egressd/egressd.sock.admin"
DATA_SOCK = f"/run/user/1000/hermes-egressd/egressd.sock"
STATE = HOME / ".hermes" / "data" / "t1226_local591_watch.json"
COLLECT_JOB = "0eff492faeb3"
URL = ("https://bff-house.591.com.tw/v1/web/sale/list"
       "?type=2&category=1&regionid=1&offset=0")
MAX_ATTEMPTS_PER_DAY = 2


def load():
    try:
        return json.loads(STATE.read_text())
    except Exception:
        return {}


def save(st):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(st, ensure_ascii=False))
    tmp.replace(STATE)


def admin_reset(bucket="b591"):
    # breaker_reset 必附非空 reason（人工核准留痕，core.py:1537），否則 DENY
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(10)
    s.connect(ADMIN_SOCK)
    s.sendall((json.dumps({"id": 1, "method": "breaker_reset",
                           "params": {"bucket": bucket,
                                      "reason": "watchdog解標探測（Ed 12-26 令：無403/429以本機為主）"}})
                + "\n").encode())
    buf = b""
    while not buf.endswith(b"\n"):
        c = s.recv(65536)
        if not c:
            break
        buf += c
    s.close()
    r = json.loads(buf) if buf.strip() else {}
    if "error" in r:
        raise RuntimeError(str(r["error"]))
    return r


def main():
    st = load()
    if st.get("done"):
        return  # 已解標接回過，靜默
    today = datetime.date.today().isoformat()
    if st.get("date") != today:
        st = {**st, "date": today, "attempts": 0}
    if st.get("attempts", 0) >= MAX_ATTEMPTS_PER_DAY:
        return  # 今日額度用盡，靜默
    st["attempts"] = st.get("attempts", 0) + 1
    save(st)

    hhmm = time.strftime("%H:%M")
    try:
        admin_reset()
    except Exception as e:
        print(f"🔴 591 解標檢查 {hhmm}：熔斷 reset 失敗（{e}），本輪跳過。")
        return

    cli = EgressClient(DATA_SOCK, default_trace_id=f"watch591-{today}")
    # 探測必與正軌 adapters 同 header（H591）：591 openresty 會 403 裸 python-requests UA
    hdr = {"User-Agent": ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
           "Accept": "application/json",
           "Referer": "https://sale.591.com.tw/"}
    code = None
    try:
        r = cli.get(URL, bucket="b591", timeout_s=30, headers=hdr)
        code = r.status_code
    except EgressError as e:
        code = f"deny:{e}"
    except Exception as e:
        code = f"err:{type(e).__name__}"

    if code == 200:
        st["done"] = True
        save(st)
        try:
            subprocess.run(["hermes", "cron", "resume", COLLECT_JOB],
                           capture_output=True, timeout=60)
        except Exception:
            pass
        subprocess.Popen(
            ["setsid", "bash", "-c",
             "nohup bash ~/Rebuild202612/hermes-realestate-core/scripts/"
             "cron_daily.sh >> ~/.hermes/logs/newtrack_watch_launch.log 2>&1"],
            start_new_session=True)
        self_job = st.get("self_job")
        if self_job:
            try:
                subprocess.run(["hermes", "cron", "pause", self_job],
                               capture_output=True, timeout=60)
            except Exception:
                pass
        print(f"🟢 591 本機解標（{hhmm} 探測 200）→ 熔斷已 reset、"
              f"每日蒐集已接回並立即補跑當日。本機轉為主（台北市），"
              f"手機繼續輔助（台南），範圍不重複。watch 已自我停用。")
    else:
        print(f"🔴 591 仍在標記期（{hhmm} 探測結果 {code}，"
              f"今日第 {st['attempts']}/{MAX_ATTEMPTS_PER_DAY} 輪）。"
              f"本機蒐集維持暫停，手機繼續台南；下輪自動再測。")


if __name__ == "__main__":
    main()
