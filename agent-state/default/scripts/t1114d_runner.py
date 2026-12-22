#!/usr/bin/env python3
"""1114D 新軌 runner（P7 第一批；任務定義＝core repo reg/tasks/t1114d.yaml）。

分層：L0 出口＝EgressClient（591 同桶 b591）；L4 解析＝adapters.probe_591_detail；
狀態機∕靜音∕終態待確認＝realestate.watch.Watchdog；交付＝stdout→tgwrap.sh
（由外層 wd 腳本決定投遞，本腳本零路由∕零數字）。
狀態檔與舊軌分開（換軌前可並行比對，互不干擾）：
  ~/Task5/data/p1114d/newtrack/state.json ＋ history.jsonl
無變更＝零輸出（靜音預設，requirements/07）。
"""
import json
import os
import sys
import time

CORE = os.path.expanduser("~/Rebuild202612/hermes-realestate-core")
sys.path.insert(0, CORE)
sys.path.insert(0, os.path.expanduser("~/Rebuild202612/hermes-egressd"))

import yaml  # noqa: E402

from egressd_client import EgressClient  # noqa: E402
from realestate import adapters  # noqa: E402
from realestate.egressd_port import EgressdPort, FetchError  # noqa: E402
from realestate.watch import Watchdog  # noqa: E402

BASE = os.path.expanduser("~/Task5/data/p1114d/newtrack")
STATE = os.path.join(BASE, "state.json")
HIST = os.path.join(BASE, "history.jsonl")
SPEC = yaml.safe_load(open(os.path.join(CORE, "reg/tasks/t1114d.yaml"),
                           encoding="utf-8"))


class StdoutDelivery:
    """L3 意圖＝alert；實際投遞由 tgwrap.sh 消費 stdout（本層零路由）。"""

    def __init__(self):
        self.buf = []

    def send(self, channel, text):
        self.buf.append(text)


def main():
    os.makedirs(BASE, exist_ok=True)
    spec = dict(SPEC["watch"], name=SPEC.get("name", ""))
    wd = Watchdog(spec, delivery=StdoutDelivery(), human=False)
    prev = {}
    if os.path.exists(STATE):
        prev = json.load(open(STATE, encoding="utf-8"))
        # 還原狀態機：喂基線（不告警路徑），再餵本班
        wd._state = {k: {kk: vv for kk, vv in v.items() if kk in spec["only"]}
                     for k, v in prev.items() if isinstance(v, dict)}
        wd._streak = {k: v["gone_streak"] for k, v in prev.items()
                      if isinstance(v, dict) and v.get("gone_streak")}
    port = EgressdPort(EgressClient(os.environ.get(
        "EGRESSD_SOCK", "/run/user/1000/hermes-egressd/egressd.sock")),
        source="591")
    snap = {}
    for hid in wd.targets:
        try:
            snap[hid] = adapters.probe_591_detail(port, hid)
        except FetchError:
            snap[hid] = {"state": "FETCH_FAIL", "price": None}  # 誠實記錄∕不驚訊號
    cur = {k: dict(v, ts=time.strftime("%Y-%m-%d %H:%M")) for k, v in snap.items()}
    alerts = wd.observe(snap)
    for k in cur:
        st = wd._streak.get(k)          # 本班計數覆寫（含剛成立時保持）
        if st:
            cur[k]["gone_streak"] = st
    cur["_pending"] = sorted(wd.pending_confirm)
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(cur, f, ensure_ascii=False, indent=1)
    with open(HIST, "a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": time.strftime("%F %T"), "cur": cur},
                           ensure_ascii=False) + "\n")
    if not prev:
        print("【1114D新軌啟動】" + ", ".join(
            f"{k}={v['state']}{v.get('price') or ''}" for k, v in snap.items()))
    elif alerts:
        wd.flush()
        for line in wd.delivery.buf:
            print(line)
    # 待人工確認（終態）→ 首次達標播一次；停追必須 Ed 決定（Ed 規則）
    for t in sorted(wd.pending_confirm):
        if t not in prev.get("_pending", []):
            print(f"【1114D待確認】591 {t} 達終態∕下架成立，追跡保持中；"
                  f"要停追請回覆 Ed 決定。")


if __name__ == "__main__":
    main()
