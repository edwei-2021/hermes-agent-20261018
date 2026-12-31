#!/usr/bin/env python3
"""演化池新成員離線驗證：A2(收縮)/A3(EWMA頻率)/N*(集成+趨勢tilt) vs A1。
271日資料最後20日、每小時取樣；配對 Brier z。"""
import json
import numpy as np
import pandas as pd

BAND, HZ = 0.5, 60
HL = 720  # A3 半衰期（分鐘）
yi = {"up": 0, "dn": 1, "none": 2}
BASE = {"BTC": [0.1185, 0.1081, 0.7734], "ETH": [0.1871, 0.1815, 0.6314]}

for sym, f in (("BTC", "btcusdt"), ("ETH", "ethusdt")):
    recs = json.load(open(f"/home/kevin/CryptoResearch/strategy/{f}_bt.json"))
    recs = recs[-24 * 20:]  # 最後20日
    df = pd.read_csv(f"/home/kevin/CryptoResearch/strategy/{f}_1m.csv")
    c = df["c"].to_numpy()
    s1m = pd.Series(np.log(c)).diff().rolling(2880).std().to_numpy()
    eye = np.eye(3)
    rows = []
    for r in recs:
        i = r["i"]
        a1 = np.array(r["v1"], float); a1 /= a1.sum()
        a2 = 0.85 * a1 + 0.15 * np.array(BASE[sym])
        # A3：對近2日起點做 EWMA 加權頻率（權重按起點距離半衰期720分）
        j = np.arange(max(0, i - 2880), i - HZ - 1)
        w = 0.5 ** ((i - j) / HL)
        cls = np.full(len(j), 2)
        up = np.zeros(len(j), bool); dn = np.zeros(len(j), bool)
        for a in range(0, len(j), 40000):
            b = min(a + 40000, len(j))
            cols = j[a:b, None] + np.arange(HZ)[None, :]
            u = (df["h"].to_numpy()[cols] / c[j[a:b], None] - 1) * 100 >= BAND
            d2 = (df["l"].to_numpy()[cols] / c[j[a:b], None] - 1) * 100 <= -BAND
            fiu = np.where(u.any(1), u.argmax(1), 9999)
            fid = np.where(d2.any(1), d2.argmax(1), 9999)
            up[a:b] = u.any(1); dn[a:b] = d2.any(1)
            wu = up[a:b] & (fiu <= fid)
            cls[a:b] = np.where(wu, 0, np.where(dn[a:b] & ~wu, 1, 2))
            up[a:b] = wu
        a3 = np.array([w[cls == k].sum() for k in range(3)])
        a3 = (a3 + 0.5) / (w.sum() + 1.5)
        # N*：集成(A1,A2,A3) 平均＋趨勢 z tilt
        e = (a1 + a2 + a3) / 3
        s = s1m[i]
        z = (0.4 * np.log(c[i] / c[i - 5]) / (s * np.sqrt(5))
             + 0.35 * np.log(c[i] / c[i - 60]) / (s * np.sqrt(60))
             + 0.25 * np.log(c[i] / c[i - 240]) / (s * np.sqrt(240))) if s > 0 else 0.0
        th = 0.15 * np.clip(z, -2, 2)
        nx = np.array([e[0] * np.exp(th), e[1] * np.exp(-th), e[2]]); nx /= nx.sum()
        y = yi[r["y"]]
        rows.append((a1, a2, a3, nx, y))
    P = {k: np.array([row[n_] for row in rows]) for n_, k in
         ((0, "A1"), (1, "A2"), (2, "A3"), (3, "N*"))}
    Y = np.array([row[4] for row in rows])
    out = {"n": len(rows)}
    b1 = np.mean((P["A1"] - eye[Y]) ** 2, axis=1)
    for k in ("A2", "A3", "N*"):
        bk = np.mean((P[k] - eye[Y]) ** 2, axis=1)
        d = bk - b1
        out[k] = {"brier": round(float(bk.mean()), 5),
                  "v1": round(float(b1.mean()), 5),
                  "z_paired": round(float(d.mean() / (d.std(ddof=1) / np.sqrt(len(d)))), 2)}
    print(sym, json.dumps(out))
