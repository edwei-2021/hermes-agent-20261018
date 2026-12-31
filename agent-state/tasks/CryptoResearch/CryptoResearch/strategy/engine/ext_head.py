#!/usr/bin/env python3
"""延長口徑「直式兩類頭」（Ed 12-14 定案：與原始三類口徑完全分軌、各自更新基準、取價時間同步）。

每 6 小時由 crypto_report.py 重生成（或手動跑）：重播近90日 1 分 K，對每個 5 分錨點——
  三類流（原始口徑用）：60分窗 上/下/未觸 頻率＋EWMA＋90日基準（池邏輯對照，此檔不直接供三類）。
  二類流（延長口徑用）：只統計「60分未觸→最終先觸哪邊(up/dn)」樣本，独立計數/EWMA/基準。
輸出 macro/ext_head.json：当下各演算法 P2 分布（A1/A2/A3/N*）、3轉2對照、回放命中率（全窗/近7日）。
命口徑：BAND=±0.5%、HZ=60 分、τ 上限=歷史 p99（實測，≤2880 分）；超過上限未觸及者不計。
"""
import json
import os
import sys
import time
import heapq

import numpy as np

BAND = 0.005
HZ = 60
STEP = 5
HL = 720.0
W2D = 2880
D90 = 90 * 1440
HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(os.path.dirname(HERE), "btcusdt_1m.csv")
OUT = os.path.expanduser("~/.hermes/profiles/invest/macro/ext_head.json")


def load(path, days=90):
    a = np.genfromtxt(path, delimiter=",", skip_header=1, dtype="f8")
    cut = a[-1, 0] - days * 86400000.0
    return a[a[:, 0] >= cut]


def first_touch_up(h, c, band):
    n = len(h)
    out = np.full(n, -1, dtype=np.int64)
    heap = []
    for t in range(n):
        thr = h[t] / (1 + band)
        while heap and heap[0][0] <= thr:
            _, j = heapq.heappop(heap)
            out[j] = t
        heapq.heappush(heap, (c[t], t))
    return out


def first_touch_dn(l, c, band):
    n = len(l)
    out = np.full(n, -1, dtype=np.int64)
    heap = []
    for t in range(n):
        thr = -l[t] / (1 - band)
        while heap and heap[0][0] <= thr:
            _, j = heapq.heappop(heap)
            out[j] = t
        heapq.heappush(heap, (-c[t], t))
    return out


def win_counts(order_t, sel, Na, window):
    """回傳 (Na,)：settle 於 [T-window, T] 且 sel 的筆數。order_t 需遞升。"""
    cum = np.cumsum(sel.astype(np.float64))
    p = np.searchsorted(order_t, np.arange(Na), side="right")
    p0 = np.searchsorted(order_t, np.arange(Na) - window, side="left")
    return cum[np.maximum(p - 1, 0)] - np.where(p0 > 0, cum[p0 - 1], 0.0)


def win_wsum(order_t, wv, Na, window):
    cum = np.cumsum(wv)
    p = np.searchsorted(order_t, np.arange(Na), side="right")
    p0 = np.searchsorted(order_t, np.arange(Na) - window, side="left")
    return cum[np.maximum(p - 1, 0)] - np.where(p0 > 0, cum[p0 - 1], 0.0)


def main():
    a = load(sys.argv[1] if len(sys.argv) > 1 else CSV)
    o, h, l, c = a[:, 1], a[:, 2], a[:, 3], a[:, 4]
    n = len(a)
    TU = first_touch_up(h, c, BAND)
    TD = first_touch_dn(l, c, BAND)

    anchors = np.arange(0, n - HZ - 60, STEP)
    Na = len(anchors)
    cls3 = np.full(n, -1, dtype=np.int8)
    extdir = np.full(n, -1, dtype=np.int8)
    extsettle = np.full(n, -1, dtype=np.int64)
    for j in anchors:
        tu, td = int(TU[j]), int(TD[j])
        f60u = tu if 0 < tu <= j + HZ else 10**9
        f60d = td if 0 < td <= j + HZ else 10**9
        if min(f60u, f60d) >= 10**9:
            cls3[j] = 2
            tu2, td2 = (tu if tu > 0 else 10**9), (td if td > 0 else 10**9)
            if tu2 < td2:
                extdir[j], extsettle[j] = 0, tu2
            elif td2 < tu2:
                extdir[j], extsettle[j] = 1, td2
            elif tu2 < 10**9:
                extdir[j], extsettle[j] = (0 if c[tu2] >= c[j] else 1), tu2
        elif f60u < f60d:
            cls3[j] = 0
        elif f60d < f60u:
            cls3[j] = 1
        else:
            cls3[j] = 0 if c[f60u] >= c[j] else 1

    # 觸及時間分布定 τ 上限（只由已完成樣本估計；最後錨點前 48h 內的）
    done = (anchors > HZ + 2880) & (cls3[anchors] == 2) & (extdir[anchors] >= 0) & (extsettle[anchors] > 0)
    taus = extsettle[anchors][done] - anchors[done] - HZ
    HMAX = min(int(np.percentile(taus, 99)) if len(taus) > 100 else 1440, 2880)
    # 超過上限的延長樣本除標
    bad = anchors[(extdir[anchors] >= 0) & ((extsettle[anchors] - anchors - HZ) > HMAX)]
    extdir[bad] = -1

    st3 = (anchors + HZ + STEP - 1) // STEP
    m3 = np.argsort(st3, kind="stable")
    st3s = st3[m3]
    cls3s = cls3[anchors][m3]
    st2v = np.where(extdir[anchors] >= 0, extsettle[anchors], -1)
    ok2 = st2v >= 0
    st2 = (st2v[ok2] + STEP - 1) // STEP
    d2 = extdir[anchors][ok2]
    o2 = np.argsort(st2, kind="stable")
    st2, d2 = st2[o2], d2[o2]

    w = 0.5 ** (-np.arange(int(max(st3s.max(), st2.max() if len(st2) else 0)) + 3) / HL * STEP)
    dec_last = 0.5 ** (Na * STEP / HL)

    cnt3w = np.column_stack([win_counts(st3s, cls3s == k, Na, W2D // STEP) for k in range(3)])
    cw3 = np.column_stack([win_wsum(st3s, np.where(cls3s == k, w[st3s], 0.0), Na, W2D // STEP) for k in range(3)])
    cnt3b = np.column_stack([win_counts(st3s, cls3s == k, Na, D90 // STEP) for k in range(3)])
    cnt2w = np.column_stack([win_counts(st2, d2 == k, Na, W2D // STEP) for k in range(2)]) if len(st2) else np.zeros((Na, 2))
    cw2 = np.column_stack([win_wsum(st2, np.where(d2 == k, w[st2], 0.0), Na, W2D // STEP) for k in range(2)]) if len(st2) else np.zeros((Na, 2))
    cnt2b = np.column_stack([win_counts(st2, d2 == k, Na, D90 // STEP) for k in range(2)]) if len(st2) else np.zeros((Na, 2))

    lr = np.zeros(n)
    lr[1:] = np.log(c[1:] / c[:-1])
    cum = np.concatenate([[0.0], np.cumsum(lr)])
    R = {}
    for mm in (5, 60, 240):
        idx = np.arange(n)
        R[mm] = cum[idx + 1] - cum[np.maximum(idx - mm + 1, 0)]
    tilts = np.zeros(Na)
    for i, j in enumerate(anchors):
        zs = []
        for mm in (5, 60, 240):
            if j <= mm + 5:
                zs.append(0.0)
                continue
            seg = R[mm][max(mm, j - 576):j:5]
            sd = float(np.std(seg)) or 1e-9
            zs.append((R[mm][j] - float(np.mean(seg))) / sd)
        tilts[i] = 0.15 * float(np.clip(np.mean(zs), -2, 2)) / 2.0
    tilt = float(tilts[-1])

    T = Na - 1
    c3 = cnt3w[T]
    t3 = c3.sum()
    a1 = c3 / t3 if t3 > 0 else np.full(3, 1 / 3.0)
    ew3 = cw3[T] * dec_last
    a3 = (ew3 + 0.5) / (ew3.sum() + 1.5)
    b3 = cnt3b[T]
    base3 = b3 / b3.sum() if b3.sum() >= 200 else np.full(3, 1 / 3.0)
    a2 = 0.85 * a1 + 0.15 * base3
    c2 = cnt2w[T]
    t2 = c2.sum()
    a1e = c2 / t2 if t2 > 0 else np.full(2, 0.5)
    ew2 = cw2[T] * dec_last
    a3e = (ew2 + 0.5) / (ew2.sum() + 1.5)
    b2 = cnt2b[T]
    base2 = b2 / b2.sum() if b2.sum() >= 200 else np.full(2, 0.5)
    a2e = 0.85 * a1e + 0.15 * base2
    en = (a1 + a2 + a3) / 3.0
    ns3 = np.maximum(en + np.array([tilt, -tilt, 0.0]), 1e-4)
    ns3 /= ns3.sum()
    ene = (a1e + a2e + a3e) / 3.0
    ns2 = np.maximum(ene + np.array([tilt, -tilt]), 1e-4)
    ns2 /= ns2.sum()

    P2 = {"A1": a1e, "A2": a2e, "A3": a3e, "N*": ns2}
    P3 = {"A1": a1, "A2": a2, "A3": a3, "N*": ns3}
    P2rn = {k: np.array([v[0], v[1]]) / max(v[0] + v[1], 1e-9) for k, v in P3.items()}

    # 回放績效（對所有 past anchor； prediction 用當時窗口值＝向量化重取 eval 列）
    warm3 = (cnt3w.sum(1) >= 288) & (np.min(cnt3w[:, :2], 1) >= 5)
    warm2 = (cnt2w.sum(1) >= 144) & (np.min(cnt2w, 1) >= 10)
    extmask = (cls3[anchors] == 2) & (extdir[anchors] >= 0)
    ev = np.where(extmask & warm2)[0]
    dec_all = 0.5 ** (ev * STEP / HL)
    yy = (extdir[anchors[ev]] == 0).astype(np.float64)
    recent7 = ev >= Na - 7 * 288
    rep, reprn = {}, {}
    c2e = cnt2w[ev]
    t2e = np.maximum(c2e.sum(1), 1e-9)
    heads_e = {"A1": c2e / t2e[:, None],
               "A3": (cw2[ev] * dec_all[:, None] + 0.5) / (cw2[ev].sum(1) * dec_all + 1.5)[:, None]}
    be = cnt2b[ev]
    bt = be.sum(1)
    base_e = np.where((bt >= 200)[:, None], be / np.maximum(bt, 1)[:, None], 0.5)
    heads_e["A2"] = 0.85 * heads_e["A1"] + 0.15 * base_e
    he = (heads_e["A1"] + heads_e["A2"] + heads_e["A3"]) / 3.0
    tev = tilts[ev]
    ne_ = np.maximum(he + np.column_stack([tev, -tev]), 1e-4)
    heads_e["N*"] = ne_ / ne_.sum(1)[:, None]
    for k, P in heads_e.items():
        hit = (P[:, 0] >= 0.5) == (yy == 1)
        br = float(((P[:, 0] - yy) ** 2 + (P[:, 1] - (1 - yy)) ** 2).mean() / 2)
        rep[k] = [int(hit.sum()), len(hit), round(br, 5), int(hit[recent7].sum()), int(recent7.sum())]
    c3r = cnt3w[ev]
    t3r = np.maximum(c3r.sum(1), 1e-9)
    heads_r = {"A1": c3r / t3r[:, None],
               "A3": (cw3[ev] * dec_all[:, None] + 0.5) / (cw3[ev].sum(1) * dec_all + 1.5)[:, None]}
    b3r = cnt3b[ev]
    bt3 = b3r.sum(1)
    base_r = np.where((bt3 >= 200)[:, None], b3r / np.maximum(bt3, 1)[:, None], 1 / 3.0)
    heads_r["A2"] = 0.85 * heads_r["A1"] + 0.15 * base_r
    hr = (heads_r["A1"] + heads_r["A2"] + heads_r["A3"]) / 3.0
    nr_ = np.maximum(hr + np.column_stack([tev, -tev, np.zeros(len(ev))]), 1e-4)
    heads_r["N*"] = nr_ / nr_.sum(1)[:, None]
    for k, P in heads_r.items():
        s = np.maximum(P[:, 0] + P[:, 1], 1e-9)
        rn = P[:, 0] / s
        hit = (rn >= 0.5) == (yy == 1)
        br = float(((rn - yy) ** 2 + ((1 - rn) - (1 - yy)) ** 2).mean() / 2)
        reprn[k] = [int(hit.sum()), len(hit), round(br, 5), int(hit[recent7].sum()), int(recent7.sum())]

    out = {"ts_gen": int(time.time()), "asof_ms": int(a[-1, 0]), "bars": int(n),
           "hmax_min": HMAX, "ext2_n_w2d": int(t2), "ext2_rate_90d": (round(float(base2[0]), 4), round(float(base2[1]), 4)),
           "P2": {k: [round(float(v[0]), 4), round(float(v[1]), 4)] for k, v in P2.items()},
           "P2rn": {k: [round(float(v[0]), 4), round(float(v[1]), 4)] for k, v in P2rn.items()},
           "replay_hit2": rep, "replay_hit_rn": reprn}
    json.dump(out, open(OUT + ".tmp", "w"))
    os.replace(OUT + ".tmp", OUT)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
