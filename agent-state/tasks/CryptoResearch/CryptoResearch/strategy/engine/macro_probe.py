#!/usr/bin/env python3
"""宏觀/流動性 → BTC 日級觸邊態 探測（Finicator 指標引用可行性）。
目標變數（由 271 日 1m K線算）：
  touch_rate = 當日每15分鐘起點、未來60分鐘觸±0.5%任一邊的比率
  range_pct  = 當日 (high-low)/close
  vol_h      = 當日 1 小時對數報酬 std
特徵：macro_daily.csv 各欄「昨日值」的 252 日滾動分位＋5日變化z。
輸出 top 相關與壓力複合分位結果。Spearman。"""
import os, sys
import numpy as np, pandas as pd

S = os.path.expanduser("~/CryptoResearch/strategy")
BAND, HZ = 0.5, 60

def btc_daily():
    b = pd.read_csv(S + "/btcusdt_1m.csv")
    c, h, l = b["c"].values, b["h"].values, b["l"].values
    n = len(b)
    # 未來 HZ 根（含 i+1..i+HZ）的最高/最低：反向 rolling
    hf = pd.Series(h[::-1]).rolling(HZ).max().values[::-1]
    lf = pd.Series(l[::-1]).rolling(HZ).min().values[::-1]
    up = hf >= c * (1 + BAND / 100.0)
    dn = lf <= c * (1 - BAND / 100.0)
    touch = (up | dn).astype(float)
    dt = pd.to_datetime(b["ms"], unit="ms", utc=True)
    day = dt.dt.strftime("%Y-%m-%d").values
    idx = np.arange(n)
    samp = idx[(dt.dt.minute.values % 15 == 0) & (idx + HZ + 1 < n)]
    g = pd.DataFrame({"day": day[samp], "touch": touch[samp]}).groupby("day").mean()
    gh = pd.DataFrame({"day": day, "o": b["o"], "h": b["h"], "l": b["l"], "c": b["c"]}).groupby("day")
    d = pd.DataFrame({"touch_rate": g["touch"]})
    ohlc = gh.agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
    d["range_pct"] = (ohlc["h"] - ohlc["l"]) / ohlc["c"] * 100
    lr = np.log(b["c"]).diff()
    lv = pd.DataFrame({"day": day, "r": lr}).dropna().groupby("day")["r"].std()
    d["vol_h"] = lv
    d["ret"] = (ohlc["c"] / ohlc["c"].shift(1) - 1) * 100
    return d

def main():
    d = btc_daily()
    m = pd.read_csv(S + "/data/macro_daily.csv", parse_dates=["date"]).set_index("date").sort_index()
    m.index = m.index.strftime("%Y-%m-%d")
    cols = [c for c in m.columns if m[c].notna().sum() > 100]
    # 滾動分位（252窗、最少60點）與 5 日變化 z
    feat = {}
    for c in cols:
        s = m[c].astype(float)
        pct = s.rolling(252, min_periods=60).apply(lambda w: (w[:-1] <= w[-1]).mean() * 100 if len(w) > 1 else np.nan, raw=True)
        dz = (s - s.shift(5)) / (s - s.shift(5)).rolling(60, min_periods=30).std()
        feat[c + "_pct1"] = pct.shift(1)
        feat[c + "_dz5"] = dz.shift(1)
    F = pd.DataFrame(feat)
    rows = []
    for tgt in ["touch_rate", "range_pct", "vol_h", "ret"]:
        for c in F.columns:
            x = F[c]
            y = d[tgt].reindex(F.index)
            ok = x.notna() & y.notna()
            if ok.sum() < 120:
                continue
            rho = pd.Series(x[ok].values).corr(pd.Series(y[ok].values), method="spearman")
            rows.append((tgt, c, round(float(rho), 3), int(ok.sum())))
    R = pd.DataFrame(rows, columns=["target", "feature", "rho", "n"])
    for tgt in ["touch_rate", "range_pct", "vol_h"]:
        t = R[R.target == tgt].reindex(R[R.target == tgt]["rho"].abs().sort_values(ascending=False).index).head(6)
        print("== %s ==" % tgt)
        print(t.to_string(index=False))
    # 壓力複合（Ed 儀表板邏輯：252日分位平均；符號=越大越危險；缺欄用備援代理、同角色不重複計）
    P = m[cols].astype(float)
    def pctl(x):
        return x.rolling(252, min_periods=60).apply(lambda w: (w[:-1] <= w[-1]).mean() * 100 if len(w) > 1 else np.nan, raw=True)
    COMP = [("VIX", 1), ("HY_OAS", 1), ("IG_OAS", 1), ("REAL10Y", 1),
            ("DXY_BROAD", 1), ("NFCI", 1), ("HY_LQD_RATIO", -1), ("DXY_ICE", 1)]
    ROLE = {"HY_OAS": "credit", "HY_LQD_RATIO": "credit", "DXY_BROAD": "usd", "DXY_ICE": "usd"}
    seen, parts, used_names = set(), [], []
    for c, s in COMP:
        if c not in P or P[c].notna().sum() < 300:
            continue
        r = ROLE.get(c, c)
        if r in seen:
            continue
        seen.add(r)
        parts.append(pctl(P[c]) if s > 0 else 100 - pctl(P[c]))
        used_names.append(c + ("(-)" if s < 0 else ""))
    stress = pd.concat(parts, axis=1).mean(axis=1).shift(1)
    y = d["touch_rate"].reindex(stress.index)
    ok = stress.notna() & y.notna()
    rho = float(pd.Series(stress[ok].values).corr(pd.Series(y[ok].values), method="spearman"))
    hi, lo = stress[ok] >= 65, stress[ok] < 35
    print("== 壓力複合(成分=%s, n=%d) ==" % (",".join(used_names), ok.sum()))
    print("rho(stress, touch_rate)=%.3f｜高壓(≥65分位)日觸邊率=%.1f%% (n=%d)｜低壓(<35)=%.1f%% (n=%d)" % (
        rho, y[ok][hi].mean() * 100, hi.sum(), y[ok][lo].mean() * 100, lo.sum()))

    # 單欄分桶（直接可懂的效應量）：Top3 特徵 ≥70 vs ≤30 分位的觸邊率差
    print("== 單欄分桶(touch_rate) ==")
    ytr = d["touch_rate"].reindex(F.index)
    for feat in ["VIX_pct1", "DXY_ICE_pct1", "HY_LQD_RATIO_pct1", "STABLE_BIL_dz5"]:
        if feat not in F:
            continue
        okb = F[feat].notna() & ytr.notna()
        x = F[feat][okb]
        hh, ll = x >= 70, x <= 30
        print("%-18s 高(≥70)=%.1f%%(n=%d) 低(≤30)=%.1f%%(n=%d) 差=%+.1fpp" % (
            feat, ytr[okb][hh].mean() * 100, hh.sum(), ytr[okb][ll].mean() * 100, ll.sum(),
            (ytr[okb][hh].mean() - ytr[okb][ll].mean()) * 100))

if __name__ == "__main__":
    main()
