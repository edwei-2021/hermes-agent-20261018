#!/usr/bin/env python3
"""預測機制離線回測器（版本對打用）。

用法: python3 backtest.py <sym_csv> [--days 60] [--stride 60]
每小時整點比較三種「60分鐘±0.5%先觸邊」預估法：
  v1  现行：近2日(2880根1m)原始歷史頻率
  c90 對照：近90日原始歷史頻率（長窗，仅加樣本）
  t1  候選：近90日＋波動度縮放（歷史窗按其σ縮放到當前σ再判觸邊）
指標：3類Brier(↓佳)、argmax命中率(參考)、上觸類可靠度分箱、紙上交易(單边0.1%費)。
輸出 JSON（喂給 repo 的 RESULTS.md）。
"""
import sys, json, argparse
import numpy as np
import pandas as pd

BAND, HZ = 0.5, 60


def precompute(h, l, c):
    """每一起點 j：往後60根的 上觸幅度% upret、下觸幅度% dnret、首次上/下觸棒序 fiup/fidn(9999=無)。"""
    n = len(c)
    m = n - HZ - 1
    upret = np.zeros(m); dnret = np.zeros(m)
    fiup = np.full(m, 9999); fidn = np.full(m, 9999)
    for s in range(0, m, 20000):
        e = min(s + 20000, m)
        cols = np.arange(s, e)[:, None] + np.arange(HZ)[None, :]
        r = h[cols] / c[s:e, None] - 1
        r2 = l[cols] / c[s:e, None] - 1
        up = r * 100 >= BAND
        dn = r2 * 100 <= -BAND
        upret[s:e] = r.max(1) * 100
        dnret[s:e] = r2.min(1) * 100
        fiup[s:e] = np.where(up.any(1), up.argmax(1), 9999)
        fidn[s:e] = np.where(dn.any(1), dn.argmax(1), 9999)
    return upret, dnret, fiup, fidn


def probs(idx, upret, dnret, fiup, fidn, scale=None):
    up = upret[idx] >= BAND
    dn = dnret[idx] <= -BAND
    if scale is not None:
        up = upret[idx] * scale >= BAND
        dn = dnret[idx] * scale <= -BAND
    w = up & (fiup[idx] <= fidn[idx])
    hit = up | dn
    n = len(idx)
    return np.array([max(w.sum(), .5), max((dn & ~w).sum(), .5), max((~hit).sum(), .5)]) / (n + 1.5)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--days", type=int, default=60)
    ap.add_argument("--stride", type=int, default=60)
    a = ap.parse_args()
    df = pd.read_csv(a.csv)
    c, h, l = df["c"].to_numpy(), df["h"].to_numpy(), df["l"].to_numpy()
    n = len(c)
    upret, dnret, fiup, fidn = precompute(h, l, c)
    sig = pd.Series(np.log(c)).diff().rolling(2880).std().to_numpy()  # 1m滾動σ(2日窗)
    hist90 = 90 * 1440
    start = max(hist90 + 61, n - a.days * 1440)
    recs = []
    for i in range(start, min(n - HZ - 1, len(upret)), a.stride):
        if sig[i] <= 0 or np.isnan(sig[i]):
            continue
        v2d = np.arange(max(0, i - 2880), i)
        v90 = np.arange(max(0, i - hist90), i)
        p = {"v1": probs(v2d, upret, dnret, fiup, fidn),
             "c90": probs(v90, upret, dnret, fiup, fidn),
             "t1": probs(v90, upret, dnret, fiup, fidn, scale=sig[i] / np.clip(sig[v90], 1e-9, None))}
        yu, yd = upret[i] >= BAND, dnret[i] <= -BAND
        y = ("up" if fiup[i] <= fidn[i] else "dn") if (yu or yd) else "none"
        yv = {"up": 0, "dn": 1, "none": 2}[y]
        rec = {"i": int(i), "y": y, "c": float(c[i])}
        for k, q in p.items():
            q = q / q.sum()
            rec[k] = [round(float(x), 4) for x in q]
            rec[k + "_brier"] = float(np.mean((q - np.eye(3)[yv]) ** 2))
            rec[k + "_hit"] = int(int(np.argmax(q)) == yv)
        recs.append(rec)
    out = {"csv": a.csv, "n": len(recs)}
    for k in ("v1", "c90", "t1"):
        b = float(np.mean([r[k + "_brier"] for r in recs]))
        hh = float(np.mean([r[k + "_hit"] for r in recs]))
        bins = {}
        for lo in (0, .2, .4, .6):
            sel = [r for r in recs if lo <= r[k][0] < lo + .2]
            if sel:
                bins[f"{lo:.1f}-{lo+.2:.2f}"] = [round(float(np.mean([r[k][0] for r in sel])), 3),
                                                 round(float(np.mean([r["y"] == "up" for r in sel])), 3), len(sel)]
        tr = []
        for r in recs:
            e = r[k][0] - r[k][1]
            if abs(e) < 0.15:
                continue
            i = r["i"]
            if i + HZ < len(c):
                tr.append((1 if e > 0 else -1) * (c[i + HZ] / c[i] - 1) * 100 - 0.2)
        eq = np.cumsum(tr) if tr else np.array([0.0])
        out[k] = {"brier": round(b, 5), "hit": round(hh, 4), "calib_up": bins,
                  "trades": len(tr),
                  "pnl_pct_sum": round(float(np.sum(tr)), 2) if tr else 0.0,
                  "trade_win%": round(100 * float(np.mean([x > 0 for x in tr])), 1) if tr else None,
                  "maxDD_pp": round(float(np.max(np.maximum.accumulate(eq) - eq)), 2) if tr else None}
        # v1 vs t1 配對差（Brier）
    d = np.array([r["t1_brier"] - r["v1_brier"] for r in recs])
    out["paired_t1_minus_v1"] = {"mean": round(float(d.mean()), 5),
                                 "se": round(float(d.std(ddof=1) / np.sqrt(len(d))), 5),
                                 "z": round(float(d.mean() / (d.std(ddof=1) / np.sqrt(len(d)))), 2)}
    from collections import Counter
    out["outcome_dist"] = dict(Counter(r["y"] for r in recs))
    with open(a.csv.replace("_1m.csv", "") + "_bt.json", "w") as f:
        json.dump(recs, f, ensure_ascii=False)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
