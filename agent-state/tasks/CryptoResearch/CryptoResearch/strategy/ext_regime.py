#!/usr/bin/env python3
"""離線配對重播：四演算法 × 兩口徑 × (現行 CUR / 改進 IMP)。
改進 = regime 條件基準（vol五分位×動能正負，取代 flat 90日基準）＋ 動能 tilt 全量化（不只 N*）。
無洩漏：T 點的條件基準只用「settle < T」且落在 T 所處 regime 的歷史錨點。
兩口徑各自累計、同一時間軸、同一取價時刻。
"""
import sys, math
import numpy as np
sys.path.insert(0, "/home/kevin/CryptoResearch/strategy")
from ext_ab2 import load, first_touch_up, first_touch_dn, BAND, HZ, STEP, HL, W2D, D90

a = load(sys.argv[1] if len(sys.argv) > 1 else "/home/kevin/CryptoResearch/strategy/btcusdt_1m.csv", days=90)
h, l, c = a[:, 2], a[:, 3], a[:, 4]
n = len(a)
TU = first_touch_up(h, c, BAND)
TD = first_touch_dn(l, c, BAND)

# ── regime 特徵（動能/波動，只用過去）──
lr = np.zeros(n); lr[1:] = np.log(c[1:] / c[:-1])
cs = np.concatenate([[0.0], np.cumsum(lr)]); cs2 = np.concatenate([[0.0], np.cumsum(lr * lr)])

def roll(mm, idx):
    lo = np.maximum(idx - mm + 1, 0)
    return cs[idx + 1] - cs[lo]
def rollstd(mm, idx):
    lo = np.maximum(idx - mm + 1, 0)
    s = cs[idx + 1] - cs[lo]; s2 = cs2[idx + 1] - cs2[lo]; k = idx - lo + 1
    return np.sqrt(np.maximum(s2 / k - (s / k) ** 2, 0))

HMAX = 2880
anchors = np.arange(720, n - HZ - HMAX - 5, STEP)
Na = len(anchors)
vol = rollstd(60, anchors)            # 過去60分已實現波動
mom = roll(60, anchors)               # 過去60分對數報酬
q = np.quantile(vol, [0.2, 0.4, 0.6, 0.8])
vq = np.digitize(vol, q)              # 0低..4高
msign = (mom > 0).astype(int)
rb = vq * 2 + msign                   # 10 regime 桶
sig2d = rollstd(2880, anchors)        # 2日σ（pool 式 z 用）
z5 = roll(5, anchors) / np.maximum(sig2d * math.sqrt(5), 1e-9)
z60 = roll(60, anchors) / np.maximum(sig2d * math.sqrt(60), 1e-9)
z240 = roll(240, anchors) / np.maximum(sig2d * math.sqrt(240), 1e-9)
theta = 0.15 * np.clip(0.4 * z5 + 0.35 * z60 + 0.25 * z240, -2, 2)  # pool.py 同式

# ── 標籤 ──
cls3 = np.full(n, -1, dtype=np.int8)
extdir = np.full(n, -1, dtype=np.int8)
extsettle = np.full(n, -1, dtype=np.int64)
for j in anchors:
    tu, td = TU[j], TD[j]
    f60u = tu if 0 < tu <= j + HZ else 10**9
    f60d = td if 0 < td <= j + HZ else 10**9
    if min(f60u, f60d) >= 10**9:
        cls3[j] = 2
        tu2 = tu if tu > 0 else 10**9; td2 = td if td > 0 else 10**9
        if tu2 < td2: extdir[j], extsettle[j] = 0, tu
        elif td2 < tu2: extdir[j], extsettle[j] = 1, td
        elif tu2 < 10**9: extdir[j], extsettle[j] = (0 if c[tu2] >= c[j] else 1), tu2
        if extsettle[j] - j - HZ > HMAX: extdir[j] = -1
    elif f60u < f60d: cls3[j] = 0
    elif f60d < f60u: cls3[j] = 1
    else: cls3[j] = 0 if c[f60u] >= c[j] else 1

# 錨序、結算序
AIDX = np.arange(Na)
st3 = (anchors + HZ + STEP - 1) // STEP
m3 = np.argsort(st3, kind="stable")           # 依結算序排（指向 anchors 位置）
rb_a = rb[np.searchsorted(anchors, anchors)]  # = rb
st3s, cls_s, rb_s = st3[m3], cls3[anchors][m3], rb[m3]

st2v = np.where(extdir[anchors] >= 0, extsettle[anchors], -1)
ok2 = st2v >= 0
st2raw = st2v[ok2]
st2 = (st2raw + STEP - 1) // STEP
d2 = extdir[anchors][ok2]; rb2 = rb[ok2]
o2 = np.argsort(st2, kind="stable")
st2, d2, rb2 = st2[o2], d2[o2], rb2[o2]

def bucket_cond_win(sorted_st, sorted_lab, sorted_rb, lab_k, b, anchors_T, win):
    """regime 桶 b、類別 lab_k，在 (T-win, T] 已結算計數（無洩漏：只用 settle<=T）。"""
    m = (sorted_rb == b) & (sorted_lab == lab_k)
    stb = sorted_st[m]
    if len(stb) == 0:
        return np.zeros(len(anchors_T))
    cum = np.arange(1, len(stb) + 1, dtype=np.float64)
    hi = np.searchsorted(stb, anchors_T, side="right")
    lo = np.searchsorted(stb, anchors_T - win, side="left")
    return cum[np.maximum(hi - 1, 0)] * (hi > 0) - cum[np.maximum(lo - 1, 0)] * (lo > 0)

D90a = D90 // STEP
base3reg = np.zeros((Na, 3)); n3reg = np.zeros(Na)
base2reg = np.zeros((Na, 2)); n2reg = np.zeros(Na)
for b in range(10):
    mb = rb == b
    for k in range(3):
        base3reg[mb, k] = bucket_cond_win(st3s, cls_s, rb_s, k, b, AIDX[mb], D90a)
    n3reg[mb] = bucket_cond_win(st3s, np.zeros_like(cls_s), rb_s, 0, b, AIDX[mb], D90a) * 0
    n3reg[mb] = sum(bucket_cond_win(st3s, cls_s, rb_s, k, b, AIDX[mb], D90a) for k in range(3))
    for k in range(2):
        base2reg[mb, k] = bucket_cond_win(st2, d2, rb2, k, b, AIDX[mb], D90a)
    n2reg[mb] = sum(bucket_cond_win(st2, d2, rb2, k, b, AIDX[mb], D90a) for k in range(2))

# flat 90日基準（現行，無洩漏）
def flat_win(sorted_st, sorted_lab, k, anchors_T, win):
    m = sorted_lab == k
    stb = sorted_st[m]
    if len(stb) == 0: return np.zeros(len(anchors_T))
    cum = np.arange(1, len(stb) + 1, dtype=np.float64)
    hi = np.searchsorted(stb, anchors_T, side="right")
    lo = np.searchsorted(stb, anchors_T - win, side="left")
    return cum[np.maximum(hi - 1, 0)] * (hi > 0) - cum[np.maximum(lo - 1, 0)] * (lo > 0)
flat3 = np.stack([flat_win(st3s, cls_s, k, AIDX, D90a) for k in range(3)], 1)
n3flat = flat3.sum(1)
flat2 = np.stack([flat_win(st2, d2, k, AIDX, D90a) for k in range(2)], 1)
n2flat = flat2.sum(1)

# 短窗頻率（2日滑窗計數 + EWMA）
w = 0.5 ** (-np.arange(int(max(st3.max(), st2.max() if len(st2) else 1)) + 3, dtype=np.float64) / HL * STEP)
def sliding(sorted_st, sorted_lab, k, K):
    sel = sorted_lab == k
    cnt = np.cumsum(sel.astype(np.float64))
    ew = np.cumsum(np.where(sel, w[sorted_st], 0.0))
    def winwin(win):
        hi = np.searchsorted(sorted_st, np.arange(Na), side="right")
        lo = np.searchsorted(sorted_st, np.arange(Na) - win // STEP, side="left")
        g = lambda arr: np.where(hi > 0, arr[np.maximum(hi - 1, 0)], 0) - np.where(lo > 0, arr[np.maximum(lo - 1, 0)], 0)
        return g(cnt), g(ew)
    return winwin(W2D)
cnt3w = np.zeros((Na, 3)); ew3w = np.zeros((Na, 3))
for k in range(3):
    cnt3w[:, k], ew3w[:, k] = sliding(st3s, cls_s, k, 3)
cnt2w = np.zeros((Na, 2)); ew2w = np.zeros((Na, 2))
if len(st2):
    for k in range(2):
        cnt2w[:, k], ew2w[:, k] = sliding(st2, d2, k, 2)
dec = 0.5 ** (np.arange(Na) * STEP / HL)

warm3 = (cnt3w.sum(1) >= 288) & (np.min(cnt3w[:, :2], 1) >= 5)
warm2 = (cnt2w.sum(1) >= 144) & (np.min(cnt2w, 1) >= 10)

def norm(p):
    s = p.sum(1, keepdims=True); s = np.where(s <= 0, 1, s); return p / s
def tilt(P, th, K):
    e = np.exp(th)
    if K == 3:
        Q = np.column_stack([P[:, 0] * e, P[:, 1] / e, P[:, 2]])
    else:
        Q = np.column_stack([P[:, 0] * e, P[:, 1] / e])
    return norm(np.maximum(Q, 1e-9))

# 各演算法的「短窗部分」
t3 = np.maximum(cnt3w.sum(1), 1)
A1 = norm(cnt3w / t3[:, None])
A3 = norm((ew3w * dec[:, None] + 0.5) / (ew3w.sum(1) + 1.5)[:, None])
t2 = np.maximum(cnt2w.sum(1), 1)
A1e = norm(cnt2w / t2[:, None])
A3e = norm((ew2w * dec[:, None] + 0.5) / (ew2w.sum(1) + 1.5)[:, None])
# 基準收縮
b3f = np.where(n3flat[:, None] >= 200, flat3 / np.maximum(n3flat, 1)[:, None], 1.0 / 3.0)
b3r = np.where(n3reg[:, None] >= 150, base3reg / np.maximum(n3reg, 1)[:, None], b3f)
b2f = np.where(n2flat[:, None] >= 200, flat2 / np.maximum(n2flat, 1)[:, None], 0.5)
b2r = np.where(n2reg[:, None] >= 150, base2reg / np.maximum(n2reg, 1)[:, None], b2f)
A2_cur = 0.85 * A1 + 0.15 * b3f
A2_imp = 0.85 * A1 + 0.15 * b3r
A2e_cur = 0.85 * A1e + 0.15 * b2f
A2e_imp = 0.85 * A1e + 0.15 * b2r
# N*（未 tilt 集成 → 各自 tilt）
ens3 = (A1 + A2_cur + A3) / 3.0; ens3i = (A1 + A2_imp + A3) / 3.0
ens2 = (A1e + A2e_cur + A3e) / 3.0; ens2i = (A1e + A2e_imp + A3e) / 3.0
# CUR: 只有 N* 帶 tilt；IMP: 全部帶 tilt
CUR3 = {"A1": A1, "A2": A2_cur, "A3": A3, "N*": tilt(ens3, theta, 3)}
IMP3 = {"A1": tilt(A1, theta, 3), "A2": tilt(A2_imp, theta, 3),
        "A3": tilt(A3, theta, 3), "N*": tilt(ens3i, theta, 3)}
CUR2 = {"A1e": A1e, "A2e": A2e_cur, "A3e": A3e, "N*e": tilt(ens2, theta, 2)}
IMP2 = {"A1e": tilt(A1e, theta, 2), "A2e": tilt(A2e_imp, theta, 2),
        "A3e": tilt(A3e, theta, 2), "N*e": tilt(ens2i, theta, 2)}

def paired(hit_imp, hit_cur):
    n10 = int(((hit_imp) & (~hit_cur)).sum()); n01 = int(((~hit_imp) & (hit_cur)).sum())
    den = math.sqrt(n10 + n01) or 1e-9
    return (n10 - n01) / den, n10, n01

def report(title, algos_cur, algos_imp, ev, y, K):
    print("\n" + title + "  (n=%d)" % len(ev))
    for name in algos_cur:
        Pc, Pi = algos_cur[name][ev], algos_imp[name][ev]
        if K == 3:
            hc = Pc.argmax(1) == y; hi_ = Pi.argmax(1) == y
            bc = ((Pc - np.eye(3)[y]) ** 2).sum(1); bi = ((Pi - np.eye(3)[y]) ** 2).sum(1)
        else:
            hc = (Pc[:, 0] >= 0.5) == (y == 0); hi_ = (Pi[:, 0] >= 0.5) == (y == 0)
            yy = np.column_stack([y == 0, y == 1])
            bc = ((Pc - yy) ** 2).sum(1); bi = ((Pi - yy) ** 2).sum(1)
        z, n10, n01 = paired(hi_, hc)
        db = bc - bi
        zb = float(db.mean() / (db.std() / math.sqrt(len(db)) + 1e-12))
        print("  %-4s 命中 %.1f%%→%.1f%%  Brier %.4f→%.4f（改善z=%+.2f）  配對z=%+.2f（救回%d/打壞%d）" % (
            name, 100 * hc.mean(), 100 * hi_.mean(), bc.mean(), bi.mean(), zb, z, n10, n01))

# Track1：所有 warm 錨點（三類）
ev1 = np.where(warm3 & (cls3[anchors] >= 0))[0]
y1 = cls3[anchors][ev1]
report("【原始口徑 三類 60分】（CUR→IMP）", CUR3, IMP3, ev1, y1, 3)
# 高vol+負動能子樣本
sub = ev1[(rb[ev1] // 2 >= 3) & ((rb[ev1] % 2) == 0)]
if len(sub) > 200:
    report("  ↳ 僅高波動+負動能 regime", CUR3, IMP3, sub, cls3[anchors][sub], 3)
# Track2：未觸且最終觸及
ev2 = np.where((cls3[anchors] == 2) & warm2 & (extdir[anchors] >= 0))[0]
y2 = extdir[anchors][ev2]
report("【延長口徑 二類】（CUR→IMP）", CUR2, IMP2, ev2, y2, 2)
# 拆解：延長軌「只換 regime 基準、tilt 維持僅 N*」（IMP2 把 tilt 全量化，A3e 曾變差）
IMP2b = {"A1e": A1e, "A2e": A2e_imp, "A3e": A3e, "N*e": tilt(ens2i, theta, 2)}
report("【延長口徑 二類 拆解：僅 regime 基準】（CUR→IMPb）", CUR2, IMP2b, ev2, y2, 2)
print("\nregime 條件樣本量分布（10桶）:", dict(zip(range(10), [int((rb == b).sum()) for b in range(10)])))
print("基準生效比：三類 regime 達標 %.0f%%｜二類 %.0f%%" % (
    100 * (n3reg >= 150).mean(), 100 * (n2reg >= 150).mean()))

# ── 橫评比：同 eval 點、同取價時刻，現行版演算法互比 ──
def head2base(P, K):
    if K == 3:
        return (P.argmax(1) == 2).astype(bool), (y1 == 2).mean()
    return (P[:, 0] >= 0.5), (y2 == 0).mean()

def cross(title, algos, ev, y, K):
    print("\n" + title)
    hits, briers, names = {}, {}, list(algos)
    for nm in names:
        P = algos[nm][ev]
        if K == 3:
            h = P.argmax(1) == y
            br = float((((P - np.eye(3)[y]) ** 2).sum(1) / 2).mean())
        else:
            h = (P[:, 0] >= 0.5) == (y == 0)
            yy = np.column_stack([y == 0, y == 1])
            br = float((((P - yy) ** 2).sum(1) / 2).mean())
        hits[nm], briers[nm] = h, br
    base_hit = (y == 2).mean() if K == 3 else max((y == 0).mean(), (y == 1).mean())
    print("  無腦基準：%s 命中率 %.1f%%" % ("恆猜未觸" if K == 3 else "恆猜多數方向", 100 * base_hit))
    for nm in names:
        P = algos[nm][ev]
        cal = float(P[:, 0].mean())
        act = float((y == 0).mean())
        print("  %-4s 命中 %5.1f%%（超額 %+5.1fpt）  Brier/2 %.4f  平均P(up) %.3f vs 實際 %.3f" % (
            nm, 100 * hits[nm].mean(), 100 * (hits[nm].mean() - base_hit), briers[nm], cal, act))
    print("  兩兩 McNemar z（行 減 列）:")
    print("       " + "".join("%7s" % n for n in names))
    for a_ in names:
        row = "  %-5s" % a_
        for b_ in names:
            if a_ == b_:
                row += "      -"
            else:
                n10 = int((hits[a_] & ~hits[b_]).sum()); n01 = int((~hits[a_] & hits[b_]).sum())
                row += "%+7.1f" % ((n10 - n01) / math.sqrt(n10 + n01) if n10 + n01 else 0.0)
        print(row)

cross("【橫比·原始口徑 三類】現行版 n=%d" % len(ev1), CUR3, ev1, y1, 3)
cross("【橫比·延長口徑 二類】現行版 n=%d" % len(ev2), CUR2, ev2, y2, 2)
