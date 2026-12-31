#!/usr/bin/env python3
"""1222A：L0 狀態詳細報告（從稽核 JSONL 彙整，零 daemon 改動）。

區間口徑：預設前 5 分鐘（cron 每 5 分鐘）＋今日累計。
閒置守則：區間零活動 → 不輸出（cron 端靜默）。
佇列註記：daemon 目前無佇列長度計數（誠實缺口），以「等待逾時數∕等待>5秒數∕在飛數」作排隊壓力信號。
"""
from __future__ import annotations

import json
import sys
import time
from collections import defaultdict
from pathlib import Path

AUDIT = Path.home() / ".hermes/logs/egressd_audit.jsonl"


def load_window(cut_ts: float):
    buckets = defaultdict(lambda: defaultdict(int))
    waited = defaultdict(list)          # bucket -> [waited_s]
    err_status = defaultdict(lambda: defaultdict(int))
    deny_reason = defaultdict(lambda: defaultdict(int))
    since = defaultdict(int)            # 今日（或全檔）累計用
    pages_done = defaultdict(int)
    for line in AUDIT.read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if r.get("ts", 0) < cut_ts:
            continue
        b = r.get("bucket", "?")
        ev = r.get("event")
        if ev == "acquire_ok":
            buckets[b]["ok"] += 1
            since["ok"] += 1
            if r.get("waited_s"):
                waited[b].append(r["waited_s"])
        elif ev == "acquire_deny":
            buckets[b]["deny"] += 1
            since["deny"] += 1
            deny_reason[b][r.get("reason") or r.get("code") or "?"] += 1
        elif ev == "complete":
            buckets[b]["done"] += 1
            since["done"] += 1
            st = r.get("http_status") or 0
            if st == 429 or 500 <= st < 600 or st == 403:
                err_status[b][str(st)] += 1
        elif ev == "gate_waiter_timed_out":
            buckets[b]["wait_to"] += 1
            since["wait_to"] += 1
        elif ev == "page_close":
            pages_done[b] += 1
    return buckets, waited, err_status, deny_reason, pages_done, since


def boot_info() -> tuple[str, float]:
    """最近一次 daemon_start 之後的運轉時數（尾向全檔找，400 行視窗曾誤報 0.0h）。"""
    up = 0.0
    lines = AUDIT.read_text(encoding="utf-8").splitlines()
    for line in reversed(lines):
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if r.get("event") == "daemon_start":
            up = time.time() - r["ts"]
            break
    return up


def main() -> int:
    win_min = float(sys.argv[1]) if len(sys.argv) > 1 else 5.0
    now = time.time()
    buckets, waited, err_status, deny_reason, pages, _since = load_window(now - win_min * 60)
    active = {b for b, c in buckets.items() if sum(c.values())}
    if not active:
        return 0  # 閒置靜默
    up = boot_info()
    lines = [f"L0 詳細報告 {time.strftime('%m-%d %H:%M')}（涵蓋前 {win_min:g} 分鐘）",
             f"daemon：運轉 {up/3600:.1f}h"]
    tot = defaultdict(int)
    for b, c in buckets.items():
        for k, v in c.items():
            tot[k] += v
    upper = tot["ok"] + tot["deny"] + tot["wait_to"]
    lines.append(f"整體：上層提出 {upper}｜核准 {tot['ok']}｜擋下 {tot['deny']}"
                 f"＋等待逾時 {tot['wait_to']}｜完成 {tot['done']}"
                 f"｜完成網頁 {sum(pages.values())}")
    lines.append("")
    lines.append("桶明細（依活動量排序）：")
    for b, c in sorted(buckets.items(), key=lambda kv: -sum(kv[1].values())):
        if not sum(c.values()):
            continue
        w = waited[b]
        seg = (f"  {b:12s} 核准{c['ok']:4d} 完成{c['done']:4d} 擋{c['deny']:3d}"
               f" 等待逾時{c['wait_to']:2d}")
        if err_status[b]:
            seg += "｜非2xx " + " ".join(f"{k}×{v}" for k, v in
                                       sorted(err_status[b].items(),
                                              key=lambda kv: -kv[1]))
        if deny_reason[b]:
            seg += "｜擋由 " + " ".join(f"{k}×{v}" for k, v in deny_reason[b].items())
        if w:
            seg += f"｜等待 avg {sum(w)/len(w):.1f}s max {max(w):.1f}s"
        if pages[b]:
            seg += f"｜網頁完成{pages[b]}"
        lines.append(seg)
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
