#!/usr/bin/env python3
# 個股條件頻率與價位帶統計（買/賣區間方法論的資料引擎）
# 用法: python3 price_zones.py <Yahoo代號>   例: 2379.TW / 3324.TWO / 6442.TW / OKLO
# 資料源: Yahoo chart range=2y（252日滾動分位統計需 ≥252 個交易日；1y 只有 ~242 天不夠）
# 注意: .TW=上市 / .TWO=上櫃；result=None 時換另一字尾重試（板別記憶可能錯）。
import subprocess, json, sys, statistics as st, datetime as dt

def fetch(sym):
    url = "https://query1.finance.yahoo.com/v8/finance/chart/%s?range=2y&interval=1d" % sym
    r = subprocess.run(["curl", "-sS", "--doh-url", "https://1.1.1.1/dns-query",
                        "-m", "30", url, "-A", "Mozilla/5.0"], capture_output=True, text=True)
    res = json.loads(r.stdout)["chart"]["result"]
    if not res:
        alt = sym.replace(".TW", "!TWO!").replace("!TWO!", ".TWO") if sym.endswith(".TW") else \
              (sym.replace(".TWO", ".TW") if sym.endswith(".TWO") else None)
        sys.exit("result=None: 代號或板別錯誤%s" % ("，試 %s" % alt if alt else ""))
    d = res[0]; ts = d["timestamp"]; q = d["indicators"]["quote"][0]
    rows = [(dt.datetime.fromtimestamp(t, dt.UTC).strftime("%Y-%m-%d"), c, v)
            for t, c, v in zip(ts, q["close"], q["volume"]) if c]
    return [x[0] for x in rows], [x[1] for x in rows], [x[2] for x in rows]

sym = sys.argv[1]
dates, c, vol = fetch(sym); n = len(c)
print("N=%d %s~%s last=%.1f" % (n, dates[0], dates[-1], c[-1]))
def ma(i, k): return sum(c[i-k+1:i+1]) / k
def fwd(i, k=5): return c[i+k] / c[i] - 1
for k in (5, 20, 60, 120, 240):
    if n >= k: print("MA%d=%.1f %s" % (k, ma(n-1, k), "現值上" if c[-1] > ma(n-1, k) else "現值下"))
yr = c[-252:]; hi, lo = max(yr), min(yr)
print("252日收盤區間 %.1f~%.1f 距高 %.1f%% 距低 %.1f%%" % (hi, lo, (c[-1]/hi-1)*100, (c[-1]/lo-1)*100))
print("近一年收盤高於現值 %d/%d (現值分位 %.0f%%)" % (sum(1 for x in yr if x > c[-1]), len(yr), 100*sum(1 for x in yr if x <= c[-1])/len(yr)))
print("1週 %.1f%% | 1月 %.1f%% | 3月 %.1f%%" % ((c[-1]/c[-6]-1)*100, (c[-1]/c[-21]-1)*100, (c[-1]/c[-61]-1)*100))
r5 = [c[i]/c[i-1]-1 for i in range(1, n)]
print("日std %.2f%% 週std %.1f%% 量能5日/20日 %.2f" % (st.pstdev(r5)*100,
      st.pstdev([c[i]/c[i-5]-1 for i in range(5, n)])*100, (sum(vol[-5:])/5)/(sum(vol[-20:])/20)))
def show(name, idxs, k=5):
    idxs = [i for i in idxs if i+k < n]
    if not idxs: print(name, "n=0"); return
    fr = [fwd(i, k) for i in idxs]
    print("%s | n=%d 勝率%.0f%% 中位%.1f%% 最差%.1f%% 最好%.1f%%" % (name, len(fr),
          100*sum(1 for x in fr if x > 0)/len(fr), sorted(fr)[len(fr)//2]*100, min(fr)*100, max(fr)*100))
show("無條件5日後", list(range(n-5)), 5); show("無條件20日後", list(range(n-20)), 20)
def zone(i):
    w = sorted(c[max(0, i-251):i+1]); return sum(1 for x in w if x <= c[i]) / len(w)
for a, b, label in [(0, .2, "0-20%低"), (.2, .4, "20-40%"), (.4, .6, "40-60%"), (.6, .8, "60-80%"), (.8, 1.01, "80-100%高")]:
    idxs = [i for i in range(252, n) if a <= zone(i) < b]
    show("價位帶%s 5日後" % label, idxs, 5); show("價位帶%s 20日後" % label, idxs, 20)
for a, b, label in [(-9, -0.10, "低於MA20逾10%"), (-0.10, -0.03, "低於MA20 3-10%"),
                    (-0.03, 0.03, "MA20±3%"), (0.03, 0.10, "高於MA20 3-10%"), (0.10, 9, "高於MA20逾10%")]:
    idxs = [i for i in range(20, n) if a <= (c[i]/ma(i, 20)-1) < b]
    show("%s(對MA20) 20日後" % label, idxs, 20)
allma = [i for i in range(240, n) if all(c[i] > ma(i, k) for k in (5, 20, 60, 120, 240))]
show("站上全部5條均線 5日後", allma, 5); show("站上全部5條均線 20日後", allma, 20)
show("近5日跌>=10% 5日後", [i for i in range(5, n) if c[i]/c[i-5]-1 <= -0.10], 5)
show("近5日跌>=10% 20日後", [i for i in range(5, n) if c[i]/c[i-5]-1 <= -0.10], 20)
show("近5日漲>=10% 5日後", [i for i in range(5, n) if c[i]/c[i-5]-1 >= 0.10], 5)
for th in (0.30, 0.40):
    show("距60日高點跌>=%d%% 5日後" % (th*100), [i for i in range(60, n) if c[i]/max(c[i-59:i+1])-1 <= -th], 5)
win = sorted(yr)
print("分位價:", {int(p*100): round(win[int(len(win)*p)], 1) for p in (.1, .2, .3, .4, .5, .6, .7, .8, .9)})
fr = sorted(fwd(i) for i in range(n-5))
print("5日報酬 p5 %.1f%% p25 %.1f%% p50 %.1f%% p75 %.1f%% p95 %.1f%%" % tuple(x*100 for x in [fr[int(len(fr)*q)] for q in (.05, .25, .5, .75, .95)]))
print("近10日:", [(dates[i], c[i]) for i in range(n-10, n)])
