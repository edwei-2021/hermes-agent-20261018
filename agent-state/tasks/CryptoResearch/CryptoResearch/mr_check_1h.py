#!/usr/bin/env python3
# BTC/ETH 均值回歸特徵 對 「1小時 ±0.5% 觸邊」與 1h/24h/168h 方向 的預測力快速檢視
# 特徵仿 repo：z-score(24h)、z-score RSI、量能 volume_z、MFI24
import subprocess, json, math, sys

def curl(u):
    r = subprocess.run(["curl","-sSL","--doh-url","https://1.1.1.1/dns-query","-m","15","-A","Mozilla/5.0",u],capture_output=True,text=True)
    return r.stdout

def fetch_klines(sym, hours=8760):
    end = int((__import__('time').time()*1000))
    start = end - hours*3600*1000
    rows=[]
    cur=start
    while cur < end:
        u=f"https://api.binance.com/api/v3/klines?symbol={sym}&interval=1h&startTime={cur}&limit=1000"
        j=json.loads(curl(u) or "[]")
        if not isinstance(j,list) or not j: break
        for k in j:
            rows.append((k[0],float(k[1]),float(k[2]),float(k[3]),float(k[4]),float(k[5])))
        cur=j[-1][0]+3600000
    return rows

def sma(x,w,i):
    if i+1<w: return None
    s=sum(x[i-w+1:i+1]); return s/w
def sstd(x,w,i):
    m=sma(x,w,i)
    if m is None: return None
    v=sum((x[j]-m)**2 for j in range(i-w+1,i+1))/w
    return math.sqrt(v)

def rsi_wilder(vals,w):
    out=[None]*len(vals)
    if len(vals)<=w: return out
    gains=[max(vals[i]-vals[i-1],0) for i in range(1,len(vals))]
    losses=[max(vals[i-1]-vals[i],0) for i in range(1,len(vals))]
    ag=sum(gains[:w])/w; al=sum(losses[:w])/w
    for i in range(w,len(vals)):
        g,l=gains[i-1],losses[i-1]
        ag=(ag*(w-1)+g)/w; al=(al*(w-1)+l)/w
        out[i]=100.0 if al==0 else 100-100/(1+ag/al)
    return out

def mfi(h,l,c,v,w,i):
    if i+1<w+1: return None
    pos=neg=0
    for j in range(i-w+1,i+1):
        tp=(h[j]+l[j]+c[j])/3; tpp=(h[j-1]+l[j-1]+c[j-1])/3
        mf=tp*v[j]
        if tp>tpp: pos+=mf
        elif tp<tpp: neg+=mf
    if neg==0: return 100.0
    return 100-100/(1+pos/neg)

def pearson(a,b):
    n=len(a)
    if n<30: return None
    ma=sum(a)/n; mb=sum(b)/n
    cov=sum((a[i]-ma)*(b[i]-mb) for i in range(n))
    va=sum((x-ma)**2 for x in a); vb=sum((x-mb)**2 for x in b)
    return cov/math.sqrt(va*vb) if va>0 and vb>0 else None

def frac(vals):
    return sum(vals)/len(vals) if vals else None

for sym in ["BTCUSDT","ETHUSDT"]:
    K=fetch_klines(sym)
    n=len(K)
    o=[k[1] for k in K]; h=[k[2] for k in K]; lo=[k[3] for k in K]; c=[k[4] for k in K]; v=[k[5] for k in K]
    rsi24=rsi_wilder(c,24); rsi_z=rsi_wilder([ (c[i]-(sma(c,24,i) or c[i])) for i in range(n)],12)
    feats={}; tg={}
    up_touch=[]; dn_touch=[]; any_touch=[]
    r1s=[]; r24s=[]; r168s=[]
    z24_list=[]
    cond={}  # bucket -> lists of (up,dn,r1)
    for i in range(200,n):
        z24=None if not sstd(c,24,i) else (c[i]-sma(c,24,i))/sstd(c,24,i)
        vz=None if not sstd(v,24,i) else (v[i]-sma(v,24,i))/sstd(v,24,i)
        mf=mfi(h,lo,c,v,24,i)
        rz=rsi_z[i]
        if z24 is None or vz is None or mf is None or rz is None: continue
        if i+168>=n: break
        # 下一根 1h bar 觸邊
        up=1 if h[i+1]>=c[i]*1.005 else 0
        dn=1 if lo[i+1]<=c[i]*0.995 else 0
        r1=c[i+1]/c[i]-1; r24=c[i+24]/c[i]-1; r168=c[i+168]/c[i]-1
        for key,fv in [("z24",z24),("rz",rz),("vz",vz),("mfi",mf)]:
            feats.setdefault(key,[]).append(fv)
            tg.setdefault((key,"r1"),[]).append(r1)
            tg.setdefault((key,"r24"),[]).append(r24)
            tg.setdefault((key,"r168"),[]).append(r168)
        z24_list.append(z24)
        up_touch.append(up); dn_touch.append(dn); any_touch.append(1 if (up or dn) else 0)
        # 條件桶：超跌 z24<=-1.5 / 超漲 z24>=1.5
        b="oversold" if z24<=-1.5 else ("overbought" if z24>=1.5 else "mid")
        cond.setdefault(b,[]).append((up,dn,r1,1 if (up or dn) else 0))
    base_up=frac(up_touch); base_dn=frac(dn_touch); base_any=frac(any_touch)
    print(f"\n==== {sym}  bars={n}  分析樣本={len(up_touch)} (約{len(up_touch)/24/30:.1f}個月)")
    print(f"基準: 下一小時觸+0.5%={base_up:.1%}  觸-0.5%={base_dn:.1%}  任一邊={base_any:.1%}")
    for bname in ["oversold","overbought","mid"]:
        arr=cond.get(bname,[])
        if len(arr)<50: continue
        print(f"  z24 {bname:>10} n={len(arr):5d}: 觸+={frac([a[0] for a in arr]):.1%} 觸-={frac([a[1] for a in arr]):.1%} 任一邊={frac([a[3] for a in arr]):.1%} 平均1h報酬={sum(a[2] for a in arr)/len(arr)*100:+.3f}%")
    for key in ["z24","rz","vz","mfi"]:
        c1=pearson(feats[key],tg[(key,"r1")]); c24=pearson(feats[key],tg[(key,"r24")]); c168=pearson(feats[key],tg[(key,"r168")])
        print(f"  corr({key:>4}): 1h {c1:+.4f} | 24h {c24:+.4f} | 168h {c168:+.4f}")
