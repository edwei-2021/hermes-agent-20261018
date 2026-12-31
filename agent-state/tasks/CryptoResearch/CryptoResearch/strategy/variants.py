#!/usr/bin/env python3
"""從已存 recs 直接測變體：mix(收縮平滑) 與交易門檻掃描（免重跑回測）。"""
import json, sys
import numpy as np

for sym in ("btcusdt", "ethusdt"):
    recs = json.load(open(f"/home/kevin/CryptoResearch/strategy/{sym}_bt.json"))
    eye = np.eye(3)
    yi = {"up": 0, "dn": 1, "none": 2}
    P1 = np.array([r["v1"] for r in recs]); P9 = np.array([r["c90"] for r in recs])
    Y = np.array([yi[r["y"]] for r in recs])
    res = {}
    for w9 in (0.0, 0.15, 0.3, 0.5):
        P = (1 - w9) * P1 + w9 * P9
        P = P / P.sum(1, keepdims=True)
        res[f"mix_w90={w9}"] = round(float(np.mean((P - eye[Y]) ** 2)), 5)
    best_w9 = min(res, key=res.get)
    w9 = float(best_w9.split("=")[1])
    P = (1 - w9) * P1 + w9 * P9; P = P / P.sum(1, keepdims=True)
    cs = np.array([r["c"] for r in recs])
    trades_scan = {}
    for th in (0.15, 0.25, 0.35):
        tr, idx = [], None
        for j, r in enumerate(recs):
            e = r["v1"][0] - r["v1"][1]
            if abs(e) < th:
                continue
            i = r["i"]
            # 60分鐘後收盤：用下一筆整點 rec 的價格近似（stride=60）
            if j + 1 < len(recs) and recs[j + 1]["i"] - i == 60:
                tr.append((1 if e > 0 else -1) * (recs[j + 1]["c"] / r["c"] - 1) * 100 - 0.2)
        trades_scan[th] = {"n": len(tr), "pnl": round(float(np.sum(tr)), 2) if tr else None,
                           "win%": round(100 * float(np.mean([x > 0 for x in tr])), 1) if tr else None}
    print(sym.upper(), json.dumps({"brier_by_mix": res, "best": best_w9,
                                   "trades_by_thresh": trades_scan}, ensure_ascii=False))
