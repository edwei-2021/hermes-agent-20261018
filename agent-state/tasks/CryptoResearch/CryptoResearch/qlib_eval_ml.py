#!/usr/bin/env python3
# qlib 評估實證：Alpha158 風格 OHLCV 因子 + LightGBM 預測「下一根 1h bar 觸 ±0.5%」
# vs 簡單條件基線（vol bucket / z24 bucket）。正統時間切分 80/20，無重疊標籤問題（label=1h）。
import subprocess, json, time, os, sys
import numpy as np, pandas as pd
import lightgbm as lgb
from sklearn.metrics import roc_auc_score

CACHE = os.path.expanduser("~/CryptoResearch/data/btc_eth_1h.csv")

def curl(u):
    r = subprocess.run(["curl","-sSL","--doh-url","https://1.1.1.1/dns-query","-m","15","-A","Mozilla/5.0",u],capture_output=True,text=True)
    return r.stdout

def fetch(sym, days=730):
    end=int(time.time()*1000); start=end-days*86400*1000; rows=[]; cur=start
    while cur<end:
        j=json.loads(curl(f"https://api.binance.com/api/v3/klines?symbol={sym}&interval=1h&startTime={cur}&limit=1000") or "[]")
        if not isinstance(j,list) or not j: break
        for k in j: rows.append([k[0],k[1],k[2],k[3],k[4],k[5]])
        cur=j[-1][0]+3600000
    return pd.DataFrame(rows,columns=["ts","open","high","low","close","volume"])

if os.path.exists(CACHE):
    df=pd.read_csv(CACHE)
else:
    parts=[fetch(s) for s in ["BTCUSDT","ETHUSDT"]]
    for s,p in zip(["BTCUSDT","ETHUSDT"],parts): p["sym"]=s
    df=pd.concat(parts).sort_values(["sym","ts"]).reset_index(drop=True)
    df.to_csv(CACHE,index=False)
for c in ["open","high","low","close","volume"]: df[c]=df[c].astype(float)

def alpha_feats(g):
    g=g.sort_values("ts").reset_index(drop=True)
    c,h,l,v,o=g["close"],g["high"],g["low"],g["volume"],g["open"]
    F=pd.DataFrame(index=g.index)
    for k in [5,10,20,30,60]:
        F[f"ROC{k}"]=c/c.shift(k)-1
        F[f"MA_K{k}"]=c/c.rolling(k).mean()-1
    for k in [5,10,20]:
        F[f"STD{k}"]=c.rolling(k).std()/c
    for k in [5,10,20,60]:
        F[f"VOLT_{k}"]=v/v.rolling(k).mean()
        F[f"CORR{k}"]=c.rolling(k).corr(np.log(v/v.shift(1).replace(0,np.nan)))
    for k in [10,20,30,60]:
        F[f"CNTD{k}"]=(c>c.shift(1)).rolling(k).mean()-(c<c.shift(1)).rolling(k).mean()
    F["RSV"]=(c-l.rolling(20).min())/(h.rolling(20).max()-l.rolling(20).min()+1e-12)
    F["SUMP"]=(c-o).abs()/(h-l+1e-12)
    F["z24"]=(c-c.rolling(24).mean())/c.rolling(24).std()
    g2=pd.concat([g.reset_index(drop=True),F],axis=1)
    return g2

df=pd.concat([alpha_feats(g) for _,g in df.groupby("sym")],ignore_index=True)
df=df.dropna().reset_index(drop=True)
# 標籤：下一根 bar
df["nx_h"]=df.groupby("sym")["high"].shift(-1); df["nx_l"]=df.groupby("sym")["low"].shift(-1); df["nx_c"]=df.groupby("sym")["close"].shift(-1)
df=df.dropna(subset=["nx_h"])
df["up_touch"]=((df["nx_h"]>=df["close"]*1.005)).astype(int)
df["dn_touch"]=((df["nx_l"]<=df["close"]*0.995)).astype(int)
feats=[c for c in df.columns if c.startswith(("ROC","MA_K","STD","VOLT","CORR","CNTD","RSV","SUMP","z24"))]

res={}
for sym in ["BTCUSDT","ETHUSDT"]:
    d=df[df["sym"]==sym].sort_values("ts").reset_index(drop=True)
    n=len(d); cut=int(n*0.8)
    tr,te=d.iloc[:cut],d.iloc[cut:]
    out=[]
    for lab in ["up_touch","dn_touch"]:
        m=lgb.LGBMClassifier(n_estimators=400,learning_rate=0.05,num_leaves=31,min_child_samples=200,
                             subsample=0.8,subsample_freq=1,verbose=-1)
        m.fit(tr[feats],tr[lab])
        p=m.predict_proba(te[feats])[:,1]
        auc_model=roc_auc_score(te[lab],p)
        # 基線1：無條件
        base=te[lab].mean()
        # 基線2：vol bucket（STD20 當風險分數）
        auc_vol=roc_auc_score(te[lab],te["STD20"])
        # 基線3：vol×方向（z24 符號調整）
        auc_z=roc_auc_score(te[lab],te["STD20"]*te["z24"].abs())
        # 命中率 lift：模型 top 10% 高信心時的實際觸邊率
        thr=np.quantile(p,0.90)
        hit_top=te[lab][p>=thr].mean()
        # 模型 vs vol-bucket 同 top10% 比較
        vt=np.quantile(te["STD20"].values,0.90)
        hit_voltop=te[lab][te["STD20"]>=vt].mean()
        out.append((lab,base,auc_model,auc_vol,round(hit_top,3),round(hit_voltop,3)))
    res[sym]=out
    print(f"\n== {sym}  样本 {n} (test {len(te)}, test期間 {te['ts'].min()}→{te['ts'].max()})")
    for lab,base,am,av,ht,hv in out:
        print(f"  {lab}: 基準率={base:.1%}  AUC 模型={am:.4f} / vol基線={av:.4f}  | top10%高信心命中率 模型={ht:.1%} / vol基線={hv:.1%}")
