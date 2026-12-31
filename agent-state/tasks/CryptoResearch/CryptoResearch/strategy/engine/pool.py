#!/usr/bin/env python3
"""演化池預估共用模块（純 stdlib，線上 1206A 直接 import）。

池成員（同口徑：未來60分鐘 ±0.5% 先觸邊三類 [up,dn,none]，和=1）：
  A1 freq2d    近2日起點uniform頻率（現行1206A推播版）
  A2 shrink    0.85*A1 + 0.15*90日基準（engine/baseline90d.json）
  A3 ewma2d    近2日起點 EWMA 加權頻率（半衰期720分，近期權重高）
  N* ensemble  mean(A1,A2,A3) ＋ 趨勢 z-tilt（5m/1h/4h 對數報酬/σ，θ=0.15*clip(z,±2)）
"""
import json
import math
import os

BAND = 0.5
HZ = 60
HL = 720.0
HERE = os.path.dirname(os.path.abspath(__file__))
BASELINE_F = os.path.join(HERE, "baseline90d.json")


def _baseline(sym):
    try:
        b = json.load(open(BASELINE_F)).get(sym)
        if b and abs(sum(b) - 1.0) < 0.05:
            s = sum(b)
            return [x / s for x in b]
    except Exception:
        pass
    return None


def _classes(h, l, c):
    """每個起點 j（0..n-HZ-1）的先觸類：0=up 1=dn 2=none（同棒雙觸以收盤歸屬）。"""
    n = len(c)
    out = []
    for j in range(n - HZ):
        base = c[j]
        up_p = base * (1 + BAND / 100.0)
        dn_p = base * (1 - BAND / 100.0)
        fiu = fid = -1
        for k in range(j + 1, j + 1 + HZ):
            if fiu < 0 and h[k] >= up_p:
                fiu = k - j
            if fid < 0 and l[k] <= dn_p:
                fid = k - j
            if fiu > 0 and fid > 0:
                break
        if fiu < 0 and fid < 0:
            out.append(2)
        elif fid < 0 or (fiu >= 0 and (fiu < fid or (fiu == fid and c[j + fiu] >= base))):
            out.append(0)
        else:
            out.append(1)
    return out


def predict(sym, bars):
    """bars: [[ms,o,h,l,c],...] 近2日+61根1分棒。回傳 {algo:[pu,pd,pn]}。"""
    if not bars or len(bars) < 700:
        return None
    h = [float(b[2]) for b in bars]
    l = [float(b[3]) for b in bars]
    c = [float(b[4]) for b in bars]
    cls = _classes(h, l, c)
    m = len(cls)
    last = m - 1
    # A1：uniform 頻率
    cnt = [0, 0, 0]
    wsum = [0.0, 0.0, 0.0]
    for j, k in enumerate(cls):
        cnt[k] += 1
        w = 0.5 ** ((last - j) / HL)
        wsum[k] += w
    t = float(m)
    a1 = [x / t for x in cnt]
    # A3：EWMA 頻率（Laplace +0.5）
    wt = sum(wsum) + 1.5
    a3 = [(x + 0.5) / wt for x in wsum]
    # A2：向90日基準收縮
    b = _baseline(sym) or a1
    a2 = [0.85 * x + 0.15 * y for x, y in zip(a1, b)]
    # N*：集成＋趨勢 tilt
    e = [(x + y + z) / 3.0 for x, y, z in zip(a1, a2, a3)]
    z = 0.0
    try:
        lr = []
        for i in range(1, len(c)):
            lr.append(math.log(c[i] / c[i - 1]))
        mu = sum(lr) / len(lr)
        sd = math.sqrt(sum((x - mu) ** 2 for x in lr) / (len(lr) - 1))
        if sd > 0:
            def _z(lag):
                return math.log(c[-1] / c[-1 - lag]) / (sd * math.sqrt(lag))
            z = 0.4 * _z(5) + 0.35 * _z(60) + 0.25 * _z(240)
    except Exception:
        z = 0.0
    th = 0.15 * max(-2.0, min(2.0, z))
    nx = [e[0] * math.exp(th), e[1] * math.exp(-th), e[2]]
    s = sum(nx)
    nx = [x / s for x in nx]
    return {"A1": a1, "A2": a2, "A3": a3, "N*": nx}
