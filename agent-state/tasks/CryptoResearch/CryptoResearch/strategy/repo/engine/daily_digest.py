#!/usr/bin/env python3
"""每日策略日報（cron 08:30 → TG 加密貨幣投資群）。演化池現況＋A1 線上評分。"""
import json, subprocess, os

S = os.path.expanduser("~/CryptoResearch/strategy")
E = S + "/engine"


def run(script, py=None):
    try:
        return subprocess.run([py or "/usr/bin/python3", script],
                              capture_output=True, text=True, timeout=90).stdout.strip()
    except Exception:
        return ""


pool_lines = run(E + "/score_pool.py").splitlines()
ver = open(S + "/repo/VERSION").read().strip() if os.path.exists(S + "/repo/VERSION") else "v2"
lines = ["📊 1206A 策略日報（機制版本 %s）" % ver]
if pool_lines:
    lines += pool_lines
try:
    out = run(S + "/score.py", os.path.expanduser("~/CryptoResearch/ft-venv/bin/python"))
    d = json.loads(out or "{}")
except Exception:
    d = {}
seg = []
for sym in ("BTC", "ETH"):
    x = d.get(sym)
    if not x:
        continue
    s = "%s｜n=%d 命中%.0f%% Brier=%.4f" % (sym, x["n"], x["hit"] * 100, x["brier"])
    p = x.get("paper")
    if p:
        s += "｜紙上 %d筆 %+.2fpp 勝率%.0f%%" % (p["trades"], p["pnl_pct_sum"], p["win%"])
    seg.append(s)
if seg:
    lines.append("A1 細分：" + "；".join(seg))
lines.append("版本庫：github.com/edwei-2021/hermes-crypto-strategy")
print("\n".join(lines))
