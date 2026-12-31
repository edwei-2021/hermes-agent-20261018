#!/usr/bin/env python3
"""每日評分：讀 1206A 線上檢核日誌（crypto_eval_log.jsonl）算
命中率／3類Brier／上觸類可靠度分箱，紙上交易需配 1m CSV（缺檔自動跳過）。
輸出 JSON 供每日 cron 摘要與 RESULTS.md。"""
import json, sys, os
import numpy as np

LOG = os.path.expanduser("~/.hermes/profiles/invest/macro/crypto_eval_log.jsonl")
CSV = {"BTC": os.path.expanduser("~/CryptoResearch/strategy/btcusdt_1m.csv"),
       "ETH": os.path.expanduser("~/CryptoResearch/strategy/ethusdt_1m.csv")}

def main():
    if not os.path.exists(LOG):
        print(json.dumps({"n": 0}))
        return
    rows = [json.loads(x) for x in open(LOG) if x.strip()]
    out = {"n": len(rows)}
    eye = np.eye(3)
    yi = {"up": 0, "dn": 1, "none": 2}
    for sym in ("BTC", "ETH"):
        rs = [r for r in rows if r["sym"] == sym]
        if not rs:
            continue
        P = np.array([[r["pu"], r["pd"], r["pn"]] for r in rs]) / 100.0
        P = P / P.sum(1, keepdims=True)
        Y = np.array([yi[r["y"]] for r in rs])
        brier = float(np.mean((P - eye[Y]) ** 2))
        hit = float(np.mean(P.argmax(1) == Y))
        bins = {}
        for lo in (0, .2, .4, .6):
            m = (P[:, 0] >= lo) & (P[:, 0] < lo + .2)
            if m.sum() >= 5:
                bins[f"{lo:.1f}+{0.2:.2f}"] = [round(float(P[m, 0].mean()), 3),
                                               round(float((Y[m] == 0).mean()), 3), int(m.sum())]
        d = {"brier": round(brier, 4), "hit": round(hit, 3), "n": len(rs), "calib_up": bins}
        # 紙上交易（需 1m CSV 對齊收盤價）
        try:
            import pandas as pd
            df = pd.read_csv(CSV[sym], usecols=["ms", "c"])
            cm = dict(zip(df["ms"].to_numpy() // 60000, df["c"].to_numpy()))
            tr = []
            for r in rs:
                e = (r["pu"] - r["pd"]) / 100.0
                if abs(e) < 0.15:
                    continue
                m0 = int(r["t"]) // 60
                c0, c1 = cm.get(m0), cm.get(m0 + 60)
                if c0 and c1:
                    tr.append((1 if e > 0 else -1) * (c1 / c0 - 1) * 100 - 0.2)
            if tr:
                eq = np.cumsum(tr)
                d["paper"] = {"trades": len(tr), "pnl_pct_sum": round(float(eq[-1]), 2),
                              "win%": round(100 * float(np.mean([x > 0 for x in tr])), 1),
                              "maxDD_pp": round(float(np.max(np.maximum.accumulate(eq) - eq)), 2)}
        except Exception as ex:
            d["paper_err"] = str(ex)[:80]
        out[sym] = d
    print(json.dumps(out, ensure_ascii=False))

if __name__ == "__main__":
    main()
