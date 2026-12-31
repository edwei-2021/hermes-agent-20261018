#!/usr/bin/env python3
"""重算 90 日無條件基準率（A2 先驗）→ engine/baseline90d.json。
用既有 271 日 1m CSV，窗口＝除最後60日評估區前的 90 日、每15分取起點。需 numpy（ft-venv）。"""
import json
import os
import numpy as np
import pandas as pd

S = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(S, "engine", "baseline90d.json")
BAND, HZ = 0.5, 60
res = {}
for sym, f in (("BTC", "btcusdt"), ("ETH", "ethusdt")):
    df = pd.read_csv(os.path.join(S, "%s_1m.csv" % f))
    h, l, c = df["h"].to_numpy(), df["l"].to_numpy(), df["c"].to_numpy()
    n = len(c)
    end = n - 60 * 1440 - 1              # 排除最後60日（與回測同口徑不偷看）
    start = max(2880, end - 90 * 1440)
    j = np.arange(start, end - HZ - 1, 15)
    cnt = np.zeros(3)
    for a in range(0, len(j), 40000):
        b = min(a + 40000, len(j))
        cols = j[a:b, None] + np.arange(HZ)[None, :]
        u = (h[cols] / c[j[a:b], None] - 1) * 100 >= BAND
        d2 = (l[cols] / c[j[a:b], None] - 1) * 100 <= -BAND
        fiu = np.where(u.any(1), u.argmax(1), 9999)
        fid = np.where(d2.any(1), d2.argmax(1), 9999)
        tu, td = u.any(1), d2.any(1)
        tie_up = np.nan_to_num(c[j[a:b] + np.minimum(fiu, HZ - 1)]) >= c[j[a:b]]
        wu = tu & (~td | (fiu < fid) | ((fiu == fid) & tie_up))
        cls = np.where(wu, 0, np.where(td & ~wu, 1, 2))
        for k in range(3):
            cnt[k] += (cls == k).sum()
    p = (cnt + 0.5) / (cnt.sum() + 1.5)
    res[sym] = [round(x, 4) for x in p]
    print(sym, res[sym], "n_starts=%d" % len(j))
json.dump(res, open(OUT, "w"))
print("BASELINE_OK", OUT)
