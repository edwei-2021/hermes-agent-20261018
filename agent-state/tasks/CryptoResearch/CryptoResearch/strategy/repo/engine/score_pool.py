#!/usr/bin/env python3
"""演化池計分器：讀 crypto_pool_log.jsonl + pool_state.json。
輸出每演算法：存活時數、n、Brier、argmax命中、與最差活體/挑戰者配對 z。
升版/汰換建議只產生文字，不自动改線上（需 Ed 核准）。純 stdlib。"""
import datetime
import json
import math
import os
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "pool_state.json")
POOLLOG = os.path.expanduser("~/.hermes/profiles/invest/macro/crypto_pool_log.jsonl")
OUT = os.path.join(HERE, "pool_score_latest.json")
YI = {"up": 0, "dn": 1, "none": 2}
MIN_H, MIN_N = 168.0, 300  # 挑戰者門檻：池內存活≥7天且樣本≥300


def score(algos):
    now = datetime.datetime.now().timestamp()
    per = {a: {"n": 0, "brier_sum": 0.0, "hit": 0, "bs": []} for a in algos}
    series = {a: {} for a in algos}  # (t,sym) -> brier
    try:
        with open(POOLLOG) as f:
            for ln in f:
                try:
                    r = json.loads(ln)
                    y = YI[r["y"]]
                    for a, p in r["P"].items():
                        if a not in per:
                            continue
                        pv = p if isinstance(p, list) else [p["up"], p["dn"], p["none"]]
                        s = sum(pv) or 1.0
                        pv = [x / s for x in pv]
                        b = sum((x - (1 if i == y else 0)) ** 2 for i, x in enumerate(pv)) / 3.0
                        d = per[a]
                        d["n"] += 1
                        d["brier_sum"] += b
                        d["bs"].append(b)
                        d["hit"] += 1 if max(range(3), key=lambda i: pv[i]) == y else 0
                        series[a][(r["t"], r["sym"])] = b
                except Exception:
                    continue
    except FileNotFoundError:
        pass
    out = {}
    for a, meta in algos.items():
        d = per.get(a, {"n": 0, "brier_sum": 0.0, "hit": 0})
        born = meta.get("born", now)
        out[a] = {"name": meta.get("name", a), "role": meta.get("role", "?"),
                  "alive_h": round((now - born) / 3600.0, 1),
                  "n": d["n"],
                  "brier": round(d["brier_sum"] / d["n"], 5) if d["n"] else None,
                  "hit": round(100.0 * d["hit"] / d["n"], 1) if d["n"] else None}
    alive = [a for a in out if out[a]["role"] == "alive" and out[a]["n"]]
    if len(alive) >= 2:
        worst = max(alive, key=lambda a: out[a]["brier"])
        out["_worst_alive"] = worst
        ch = "N*" if out.get("N*", {}).get("n") else None
        if ch and ch in alive + ["N*"] and ch != worst and out[ch]["n"]:
            common = set(series[ch]) & set(series[worst])
            ds = [series[ch][k] - series[worst][k] for k in common]
            if len(ds) >= 30:
                m = st.mean(ds)
                se = st.stdev(ds) / math.sqrt(len(ds)) if st.stdev(ds) > 0 else 0
                z = -m / se if se else 0.0  # 正 z = 挑戰者較好
                verdict = {"vs": worst, "n_paired": len(ds), "z": round(z, 2),
                           "eligible": out[worst]["alive_h"] >= MIN_H and len(ds) >= MIN_N,
                           "qualified": z >= 2.0}
                if verdict["eligible"] and verdict["qualified"]:
                    verdict["action"] = "建議以 N*(%s) 汰換 %s(%s)——待 Ed 核准" % (
                        out["N*"]["name"], worst, out[worst]["name"])
                out["_challenger"] = verdict
    json.dump(out, open(OUT, "w"), ensure_ascii=False, indent=1)
    return out


def ext_lines(algos):
    """延長口徑（Ed 12-12、12-14 二類；12-14b 起優先直2頭 P2 欄）：60分未觸→最終觸及才結算。
    新紀錄自帶直2頭二類分布 P2/pd2（獨立基準）；舊紀錄退為三類 up/dn 正規化（3轉2）。"""
    extlog = os.path.expanduser("~/.hermes/profiles/invest/macro/crypto_ext_log.jsonl")
    try:
        rows = [json.loads(l) for l in open(extlog)]
    except Exception:
        return []
    if not rows:
        return []
    n_direct = sum(1 for r in rows if (r.get("P2") or {}))
    out = ["📐 延長口徑（60分未觸→最終觸及結算；二類 up/dn 無未觸類）｜已結算 %d 筆（其中直2頭口徑 %d 筆）" % (len(rows), n_direct)]
    import math
    for a in [x for x in ("A1", "A2", "A3", "N*") if x in algos]:
        n = h = 0
        bsum = 0.0
        for r in rows:
            p2 = (r.get("P2") or {}).get(a)
            if not p2:
                p = (r.get("P") or {}).get(a)
                if not p:
                    continue
                pv = p if isinstance(p, list) else [p["up"], p["dn"], p["none"]]
                s2 = pv[0] + pv[1]
                if s2 <= 0:
                    continue
                p2 = [pv[0] / s2, pv[1] / s2]  # 舊紀錄：3轉2 正規化
            y2 = 0 if r["dir"] == "up" else 1
            bsum += ((p2[0] - (1 if y2 == 0 else 0)) ** 2 + (p2[1] - (1 if y2 == 1 else 0)) ** 2) / 2.0
            n += 1
            h += 1 if (0 if p2[0] >= p2[1] else 1) == y2 else 0
        if n:
            z = (h - 0.5 * n) / (math.sqrt(n) * 0.5) if n else 0.0
            out.append("%s｜方向命中 %.0f%%（z=%.1f vs 50%%）｜Brier(2類)=%.4f" % (a, 100.0 * h / n, z, bsum / n))
    out.append("（二類分布＝12/14 起直2頭獨立學習延長流；此前＝3類 up/dn 正規化；基準命中率50%、基準Brier 0.25）")
    return out


def lines():
    algos = json.load(open(STATE))["algos"]
    s = score(algos)
    order = [a for a in ("A1", "A2", "A3", "N*") if a in s]
    out = ["🧬 演化池現況（3活體＋1挑戰者；±0.5%×60分，主指標 Brier）"]
    for a in order:
        d = s[a]
        star = "（推播中）" if a == "A2" else ("（挑戰者）" if d["role"] == "challenger" else "")
        out.append("%s %s%s｜存活 %.0f 小時｜n=%s｜Brier=%s｜命中%s%%" % (
            a, d["name"], star, d["alive_h"], d["n"],
            d["brier"] if d["brier"] is not None else "—",
            d["hit"] if d["hit"] is not None else "—"))
    w = s.get("_worst_alive")
    if w:
        out.append("目前最差活體：%s(%s)" % (w, s[w]["name"]))
    c = s.get("_challenger")
    if c:
        if "action" in c:
            out.append("🔁 " + c["action"])
        else:
            out.append("挑戰者配對 z=%.2f（vs %s，n=%d；需 z≥2 且雙方樣本≥%d、最差活體池齡≥%.0f 小時才提汰換）" % (
                c["z"], c["vs"], c["n_paired"], MIN_N, MIN_H))
    if s.get("N*", {}).get("n", 0) == 0:
        out.append("（池日誌尚在累積，第一筆定案約在預估後 61 分鐘）")
    out += ext_lines(algos)
    return out


if __name__ == "__main__":
    print("\n".join(lines()))
