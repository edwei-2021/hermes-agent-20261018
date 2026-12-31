#!/usr/bin/env python3
"""離線 A/B v2（Ed 12-14）：延長口徑 二類分布——「三類正規化(3轉2)」vs「直接學(直2)」。
向量化 first-passage（单调栈 next-touch），滑窗頻率/EWMA（numpy），双流同步起點、各自基準。
數據：btcusdt_1m.csv 近90日；±0.5%、60分窗；未觸→最終觸及（HMAX=τ p99 實測）。"""
import sys
import numpy as np

BAND = 0.005
HZ = 60
STEP = 5
HL = 720.0
W2D = 2880
D90 = 90 * 1440


def load(path, days=90):
    a = np.genfromtxt(path, delimiter=",", skip_header=1, dtype="f8")
    cut = a[-1, 0] - days * 86400000.0
    return a[a[:, 0] >= cut]


def first_touch_up(h, c, band):
    """TU[j] = min{t>j : h[t] >= c[j]*(1+band)}，堆掃描 O(n log n)。"""
    import heapq
    n = len(h)
    out = np.full(n, -1, dtype=np.int64)
    heap = []  # (c[j], j)
    for t in range(n):
        thr = h[t] / (1 + band)
        while heap and heap[0][0] <= thr:
            _, j = heapq.heappop(heap)
            if j < t:
                out[j] = t
        heapq.heappush(heap, (c[t], t))
    return out


def first_touch_dn(l, c, band):
    """TD[j] = min{t>j : l[t] <= c[j]*(1-band)}。"""
    import heapq
    n = len(l)
    out = np.full(n, -1, dtype=np.int64)
    heap = []  # (-c[j], j)
    for t in range(n):
        thr = -l[t] / (1 - band)
        while heap and heap[0][0] <= thr:
            _, j = heapq.heappop(heap)
            if j < t:
                out[j] = t
        heapq.heappush(heap, (-c[t], t))
    return out


def main():
    a = load(sys.argv[1] if len(sys.argv) > 1 else "btcusdt_1m.csv")
    o, h, l, c = a[:, 1], a[:, 2], a[:, 3], a[:, 4]
    n = len(a)
    print("bars=%d 覆蓋天數=%.1f" % (n, n / 1440.0))
    TU = first_touch_up(h, c, BAND)  # 上觸首達時間軸索引
    TD = first_touch_dn(l, c, BAND)

    # 抽樣測 τ 分布定 HMAX
    rng = np.random.default_rng(7)
    probe = rng.choice(n - HZ - 3000, 3000, replace=False)
    taus = []
    nnone = 0
    for j in probe:
        tu, td = TU[j], TD[j]
        f60u = tu if 0 < tu <= j + HZ else 10**9
        f60d = td if 0 < td <= j + HZ else 10**9
        if min(f60u, f60d) >= 10**9:
            nnone += 1
            tu2 = tu if tu > 0 else 10**9
            td2 = td if td > 0 else 10**9
            t = min(tu2, td2)
            if t < 10**9 and t < j + 3000:
                taus.append(t - j - HZ)
    taus = np.sort(np.array(taus))
    p50, p90, p99 = (int(np.percentile(taus, p)) for p in (50, 90, 99))
    HMAX = min(int(p99), 2880)
    print("未觸佔比=%.0f%% τ: p50=%d p90=%d p99=%d 分鐘（未觸後最終觸及 p99 內）" % (
        100.0 * nnone / len(probe), p50, p90, p99))

    anchors = np.arange(0, n - HZ - HMAX - 5, STEP)
    # 每個起點的三類與延長 label
    cls3 = np.full(n, -1, dtype=np.int8)
    extdir = np.full(n, -1, dtype=np.int8)
    extsettle = np.full(n, -1, dtype=np.int64)
    for j in anchors:
        tu, td = TU[j], TD[j]
        f60u = tu if 0 < tu <= j + HZ else 10**9
        f60d = td if 0 < td <= j + HZ else 10**9
        if min(f60u, f60d) >= 10**9:
            cls3[j] = 2
            tu2 = tu if tu > 0 else 10**9
            td2 = td if td > 0 else 10**9
            if tu2 < td2:
                extdir[j], extsettle[j] = 0, tu
            elif td2 < tu2:
                extdir[j], extsettle[j] = 1, td
            elif tu2 < 10**9:
                extdir[j], extsettle[j] = (0 if c[tu2] >= c[j] else 1), tu2
            if extsettle[j] - j - HZ > HMAX:
                extdir[j] = -1
        elif f60u < f60d:
            cls3[j] = 0
        elif f60d < f60u:
            cls3[j] = 1
        else:
            cls3[j] = 0 if c[f60u] >= c[j] else 1
    cnt = np.bincount(cls3[anchors][cls3[anchors] >= 0], minlength=3)
    tot = cnt.sum()
    print("起點全體三類: up %.1f%% dn %.1f%% none %.1f%%" % tuple(100 * cnt / tot))

    # 時間軸（錨索引）、settle 錨序
    st3 = (anchors + HZ + STEP - 1) // STEP  # 60分結算可知的錨序
    m3 = np.argsort(st3, kind="stable")
    st2v = np.where(extdir[anchors] >= 0, extsettle[anchors], -1)
    ok2 = st2v >= 0
    st2 = (st2v[ok2] + STEP - 1) // STEP
    d2 = extdir[anchors][ok2]
    o2 = np.argsort(st2, kind="stable")
    st2, d2 = st2[o2], d2[o2]

    # 預計算 EWMA（無衰減視角的等價式：權重 0.5^((T - settle)/HL)，T=當前錨序）
    # 滑窗內 ewma_k(T) = 0.5^(T/HL) * Σ_{settle∈[T-W,T]} 0.5^(-settle/HL)·[y=k]，用累加器＋窗口剔除
    Na = len(anchors)
    res = {"rn": {x: [0, 0, 0.0] for x in ("A1", "A2", "A3", "N*")},
           "dr": {x: [0, 0, 0.0] for x in ("A1e", "A2e", "A3e", "N*e")}}
    w = 0.5 ** (-np.arange(int(max(st3.max(), st2.max())) + 3, dtype=np.float64) / HL * STEP)  # 0.5^(-t/HL)
    cw3 = np.zeros((Na, 3))
    for k in range(3):
        sel = cls3[anchors][m3] == k
        cum = np.cumsum(np.where(sel, w[st3[m3]], 0.0))
        p = np.searchsorted(st3, np.arange(Na), side="right")
        p0 = np.searchsorted(st3, np.arange(Na) - W2D // STEP, side="left")
        cw3[:, k] = cum[np.maximum(p - 1, 0)] - np.where(p0 > 0, cum[p0 - 1], 0.0)
    cnt3w = np.zeros((Na, 3))
    for k in range(3):
        sel = cls3[anchors][m3] == k
        cum = np.cumsum(sel.astype(np.float64))
        p = np.searchsorted(st3, np.arange(Na), side="right")
        p0 = np.searchsorted(st3, np.arange(Na) - W2D // STEP, side="left")
        cnt3w[:, k] = cum[np.maximum(p - 1, 0)] - np.where(p0 > 0, cum[p0 - 1], 0.0)
    cw2 = np.zeros((Na, 2))
    cnt2w = np.zeros((Na, 2))
    cum2d = [np.cumsum(np.where(d2 == k, w[st2], 0.0)) for k in range(2)]
    cum2c = [np.cumsum((d2 == k).astype(np.float64)) for k in range(2)]
    for k in range(2):
        p = np.searchsorted(st2, np.arange(Na), side="right")
        p0 = np.searchsorted(st2, np.arange(Na) - W2D // STEP, side="left")
        cw2[:, k] = cum2d[k][np.maximum(p - 1, 0)] - np.where(p0 > 0, cum2d[k][np.maximum(p0 - 1, 0)], 0.0)
        cnt2w[:, k] = cum2c[k][np.maximum(p - 1, 0)] - np.where(p0 > 0, cum2c[k][np.maximum(p0 - 1, 0)], 0.0)
    # 90日基準流（直2用）：全 settled 史無窗內計數改 D90 窗
    cw2b = np.zeros((Na, 2))
    cnt2b = np.zeros((Na, 2))
    for k in range(2):
        p = np.searchsorted(st2, np.arange(Na), side="right")
        p0 = np.searchsorted(st2, np.arange(Na) - D90 // STEP, side="left")
        cw2b[:, k] = cum2c[k][np.maximum(p - 1, 0)] - np.where(p0 > 0, cum2c[k][np.maximum(p0 - 1, 0)], 0.0)
    cnt2b = cw2b
    # 90日三類基準（3轉2 的 A2 用，與直2 A2 對稱）
    cnt3b = np.zeros((Na, 3))
    for k in range(3):
        sel = cls3[anchors][m3] == k
        cum = np.cumsum(sel.astype(np.float64))
        p = np.searchsorted(st3, np.arange(Na), side="right")
        p0 = np.searchsorted(st3, np.arange(Na) - D90 // STEP, side="left")
        cnt3b[:, k] = cum[np.maximum(p - 1, 0)] - np.where(p0 > 0, cum[p0 - 1], 0.0)

    # 起點的 tilt 特徵（對數報酬 z，滾動和向量化）
    lr = np.zeros(n)
    lr[1:] = np.log(c[1:] / c[:-1])
    cum = np.concatenate([[0.0], np.cumsum(lr)])

    def rollsum(mm):
        idx = np.arange(n)
        lo = np.maximum(idx - mm + 1, 0)
        return cum[idx + 1] - cum[lo]
    R = {mm: rollsum(mm) for mm in (5, 60, 240)}
    tilts = np.zeros(len(anchors))
    for i, j in enumerate(anchors):
        zs = []
        for mm in (5, 60, 240):
            if j <= mm + 5:
                zs.append(0.0)
                continue
            seg = R[mm][max(mm, j - 576):j:5]
            sd = float(np.std(seg)) or 1e-9
            zs.append((R[mm][j] - float(np.mean(seg))) / sd)
        tilts[i] = 0.15 * np.clip(np.mean(zs), -2, 2) / 2.0

    dec = 0.5 ** (np.arange(Na) * STEP / HL)  # 0.5^(T/HL)
    ext_mask = cls3[anchors] == 2
    warm3 = (cnt3w.sum(1) >= 288) & (np.min(cnt3w[:, :2], 1) >= 5)
    warm2 = (cnt2w.sum(1) >= 144) & (np.min(cnt2w, 1) >= 10)
    eval_i = np.where(ext_mask & warm3 & warm2 & (extdir[anchors] >= 0))[0]

    T = anchors[eval_i] // STEP if False else eval_i
    # 3轉2
    c3 = cnt3w[eval_i]
    t3 = c3.sum(1)
    a1 = c3 / t3[:, None]
    ew3 = cw3[eval_i] * dec[eval_i][:, None]
    a3 = (ew3 + 0.5) / (ew3.sum(1) + 1.5)[:, None]
    b3 = cnt3b[eval_i]
    bt3 = b3.sum(1)
    base3 = np.where((bt3 >= 200)[:, None], b3 / np.maximum(bt3, 1)[:, None], 1.0 / 3.0)
    a2 = 0.85 * a1 + 0.15 * base3
    tt = tilts[eval_i]
    en = (a1 + a2 + a3) / 3.0
    ns = en + np.column_stack([tt, -tt, np.zeros_like(tt)])
    ns = np.maximum(ns, 1e-4)
    ns /= ns.sum(1)[:, None]
    # 直2
    c2 = cnt2w[eval_i]
    t2 = c2.sum(1)
    a1e = c2 / t2[:, None]
    ew2 = cw2[eval_i] * dec[eval_i][:, None]
    a3e = (ew2 + 0.5) / (ew2.sum(1) + 1.5)[:, None]
    b2 = cnt2b[eval_i]
    bt = b2.sum(1)
    base = np.where((bt >= 200)[:, None], b2 / np.maximum(bt, 1)[:, None], 0.5)
    a2e = 0.85 * a1e + 0.15 * base
    ene = (a1e + a2e + a3e) / 3.0
    nse = ene + np.column_stack([tt, -tt])
    nse = np.maximum(nse, 1e-4)
    nse /= nse.sum(1)[:, None]

    y = extdir[anchors[eval_i]]
    yy = np.column_stack([y == 0, y == 1])
    print("\n可評樣本 n=%d" % len(eval_i))
    print("\n【3轉2（正規化）】")
    for name, P in (("A1", a1), ("A2", a2), ("A3", a3), ("N*", ns)):
        s2n = P[:, 0] + P[:, 1]
        rn = np.where(s2n > 1e-9, P[:, 0] / np.maximum(s2n, 1e-9), 0.5)
        hit = float(((rn >= 0.5) == (y == 0)).mean())
        br = float((((rn - yy[:, 0]) ** 2 + ((1 - rn) - yy[:, 1]) ** 2) / 2).mean())
        res["rn"][name] = (hit, br, float(rn.mean()))
        print("  %s｜命中 %.1f%%｜Brier=%.4f｜平均P(up)=%.3f" % (name, 100 * hit, br, rn.mean()))
    print("【直2（延長流自學）】")
    for name, P in (("A1e", a1e), ("A2e", a2e), ("A3e", a3e), ("N*e", nse)):
        hit = float(((P[:, 0] >= 0.5) == (y == 0)).mean())
        br = float((((P[:, 0] - yy[:, 0]) ** 2 + (P[:, 1] - yy[:, 1]) ** 2) / 2).mean())
        res["dr"][name] = (hit, br, float(P[:, 0].mean()))
        print("  %s｜命中 %.1f%%｜Brier=%.4f｜平均P(up)=%.3f" % (name, 100 * hit, br, P[:, 0].mean()))
    s2nA2 = a2[:, 0] + a2[:, 1]
    rnA2 = np.where(s2nA2 > 1e-9, a2[:, 0] / np.maximum(s2nA2, 1e-9), 0.5)
    print("法際差 |ΔP(up)| 平均=%.3f 中位=%.3f" % (
        float(np.abs(a2e[:, 0] - rnA2).mean()), float(np.median(np.abs(a2e[:, 0] - rnA2)))))


if __name__ == "__main__":
    main()
