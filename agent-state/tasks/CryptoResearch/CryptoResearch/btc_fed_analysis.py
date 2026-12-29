#!/usr/bin/env python3
# BTC vs 聯準會利率：制度分類統計＋週期事件研究（FRED FEDFUNDS 月線 × Binance BTCUSDT 月線）
import subprocess, json, time
import pandas as pd, numpy as np

def curl(u):
    r=subprocess.run(["curl","-sSL","--doh-url","https://1.1.1.1/dns-query","-m","20","-A","Mozilla/5.0",u],capture_output=True,text=True)
    return r.stdout

ff=pd.read_csv("/home/kevin/CryptoResearch/fedfunds.csv")
ff.columns=["date","ffr"]
ff["date"]=pd.to_datetime(ff["date"]); ff["ffr"]=pd.to_numeric(ff["ffr"],errors="coerce")
ff["ym"]=ff["date"].dt.to_period("M")
ff=ff.dropna(subset=["ffr"])

rows=[]; cur=0
while True:
    j=json.loads(curl(f"https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=1M&startTime={cur}&limit=500") or "[]")
    if not isinstance(j,list) or not j: break
    for k in j: rows.append([k[0],k[1],k[4]])
    cur=j[-1][0]+1
    if int(time.time()*1000)<j[-1][0]: break
btc=pd.DataFrame(rows,columns=["ms","open","close"])
btc["open"]=btc["open"].astype(float); btc["close"]=btc["close"].astype(float)
btc["date"]=pd.to_datetime(btc["ms"],unit="ms",utc=True).dt.tz_localize(None)
btc["ym"]=btc["date"].dt.to_period("M")
btc["ret"]=100*(btc["close"]/btc["open"]-1)

m=pd.merge(btc[["ym","ret","close"]],ff[["ym","ffr"]],on="ym")
m["d_ffr"]=m["ffr"].diff()
m["d3"]=m["ffr"]-m["ffr"].shift(3)
def regime(d):
    if pd.isna(d): return None
    if d>=0.10: return "升息"
    if d<=-0.10: return "降息"
    return "持平"
m["regime3"]=m["d3"].map(regime)          # 以當月前三個月利率方向分制度
m["regime1"]=m["d_ffr"].map(regime)       # 当月立即方向

print("=== 制度 vs BTC 月報酬（2017-08 起，n=%d 月）===" % len(m))
for col in ["regime1","regime3"]:
    g=m.dropna(subset=[col,"ret"]).groupby(col)["ret"]
    print(f"\n[{col}]")
    for k,sub in m.dropna(subset=[col,"ret"]).groupby(col):
        print(f"  {k}: n={len(sub)}  平均{sub['ret'].mean():+.1f}%  中位{sub['ret'].median():+.1f}%  下跌月占{(sub['ret']<0).mean()*100:.0f}%")

mm=m.dropna(subset=["ret","d_ffr"])
print("\n=== 相關（月報酬 vs ΔFFR 當月）: r=%.3f (n=%d)" % (mm["ret"].corr(mm["d_ffr"]),len(mm)))
for lag in [1,2,3]:
    x=m["d_ffr"].shift(lag)
    print("=== 相關（月報酬 vs ΔFFR %d個月前）: r=%.3f" % (lag,m['ret'].corr(x)))
print("=== 相關（月報酬 vs 利率水準FFR）: r=%.3f" % mm["ret"].corr(mm["ffr"]))

print("\n=== 事件研究：關鍵轉折 ±6 個月 BTC 累計報酬 ===")
def episode(label,ym0):
    p=pd.Period(ym0,"M"); s=m[m["ym"]==p]
    if s.empty or pd.isna(s["close"].iloc[0]): print(f"  {label}: 無資料"); return
    base=s["close"].iloc[0]; idx=s.index[0]
    out=[]
    for off in [-3,3,6,12]:
        j=idx+off
        if 0<=j<len(m): out.append("%+d月 %+.0f%%" % (off,100*(m['close'].iloc[j]/base-1)))
    print(f"  {label}（基準 {ym0}）: "+"｜".join(out))
for lab,p in [("2018 升息循环(12月)缺→用2018-01","2018-01"),("2022-03 升息啟動","2022-03"),
              ("2023-07 最后一次升息","2023-07"),("2024-09 首次降息","2024-09"),
              ("2025-10 降息尾聲/見頂區","2025-10"),("2026-09 重启升息","2026-09")]:
    episode(lab,p)
print("\n近期月線: ")
print(m.tail(16)[["ym","ffr","ret","close"]].to_string(index=False))
