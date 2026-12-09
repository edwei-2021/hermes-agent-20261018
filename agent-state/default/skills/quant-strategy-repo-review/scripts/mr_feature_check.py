#!/usr/bin/env python3
# Mean-reversion feature utility check: fetch Binance hourly klines (curl + doh, paginated),
# compute z-score(24h)/z-score RSI/volume-z/MFI features, then report (a) Pearson corr of
# each feature vs forward returns at 1h/24h/168h and (b) conditional probability of the
# next bar touching +/-BAND% (touch = bar high/low crosses band off current close) by
# z-score state bucket, vs unconditional baseline. Answers "does feature X help predict
# the +/-BAND% move?" for direction vs event-probability separately.
# Usage: python3 mr_feature_check.py [SYMBOL ...]   (default BTCUSDT ETHUSDT)
import subprocess, json, math, time, sys

BAND = 0.005
HOURS = 8760

def curl(u):
    r = subprocess.run(["curl","-sSL","--doh-url","https://1.1.1.1/dns-query","-m","15","-A","Mozilla/5.0",u],capture_output=True,text=True)
    return r.stdout

def fetch_klines(sym, hours=HOURS):
    end = int(time.time()*1000); cur = end - hours*3600*1000; rows=[]
    while cur < end:
        u=f"https://api.binance.com/api/v3/klines?symbol={sym}&interval=1h&startTime={cur}&limit=1000"
        j=json.loads(curl(u) or "[]")
        if not isinstance(j,list) or not j: break
        for k in j: rows.append((k[0],float(k[1]),float(k[2]),float(k[3]),float(k[4]),float(k[5])))
        cur=j[-1][0]+3600000
    return rows

def sma(x,w,i):
    return None if i+1<w else sum(x[i-w+1:i+1])/w
def sstd(x,w,i):
    m=sma(x,w,i)
    if m is None: return None
    return math.sqrt(sum((x[j]-m)**2 for j in range(i-w+1,i+1))/w)
def rsi_wilder(vals,w):
    out=[None]*len(vals)
    if len(vals)<=w: return out
    gains=[max(vals[i]-vals[i-1],0) for i in range(1,len(vals))]
    losses=[max(vals[i-1]-vals[i],0) for i in range(1,len(vals))]
    ag=sum(gains[:w])/w; al=sum(losses[:w])/w
    for i in range(w,len(vals)):
        ag=(ag*(w-1)+gains[i-1])/w; al=(al*(w-1)+losses[i-1])/w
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
    return 100.0 if neg==0 else 100-100/(1+pos/neg)
def pearson(a,b):
    n=len(a)
    if n<30: return None
    ma=sum(a)/n; mb=sum(b)/n
    cov=sum((a[i]-ma)*(b[i]-mb) for i in range(n))
    va=sum((x-ma)**2 for x in a); vb=sum((x-mb)**2 for x in b)
    return cov/math.sqrt(va*vb) if va>0 and vb>0 else None
def frac(vals): return sum(vals)/len(vals) if vals else None

for sym in (sys.argv[1:] or ["BTCUSDT","ETHUSDT"]):
    K=fetch_klines(sym); n=len(K)
    o=[k[1] for k in K]; h=[k[2] for k in K]; lo=[k[3] for k in K]; c=[k[4] for k in K]; v=[k[5] for k in K]
    rsi_z=rsi_wilder([ (c[i]-(sma(c,24,i) or c[i])) for i in range(n)],12)
    feats={}; tg={}; up_touch=[]; dn_touch=[]; any_touch=[]; cond={}
    for i in range(200,n):
        s24=sstd(c,24,i); sv=sstd(v,24,i)
        z24=None if not s24 else (c[i]-sma(c,24,i))/s24
        vz=None if not sv else (v[i]-sma(v,24,i))/sv
        mf=mfi(h,lo,c,v,24,i); rz=rsi_z[i]
        if None in (z24,vz,mf,rz): continue
        if i+168>=n: break
        up=1 if h[i+1]>=c[i]*(1+BAND) else 0
        dn=1 if lo[i+1]<=c[i]*(1-BAND) else 0
        r1=c[i+1]/c[i]-1; r24=c[i+24]/c[i]-1; r168=c[i+168]/c[i]-1
        for key,fv in [("z24",z24),("rz",rz),("vz",vz),("mfi",mf)]:
            feats.setdefault(key,[]).append(fv)
            tg.setdefault((key,"r1"),[]).append(r1)
            tg.setdefault((key,"r24"),[]).append(r24)
            tg.setdefault((key,"r168"),[]).append(r168)
        up_touch.append(up); dn_touch.append(dn); any_touch.append(1 if (up or dn) else 0)
        b="oversold" if z24<=-1.5 else ("overbought" if z24>=1.5 else "mid")
        cond.setdefault(b,[]).append((up,dn,r1,1 if (up or dn) else 0))
    print(f"\n==== {sym}  bars={n}  samples={len(up_touch)} (~{len(up_touch)/24/30:.1f} months)")
    print(f"baseline: next-bar touch +{BAND*100:.1f}%={frac(up_touch):.1%}  -{BAND*100:.1f}%={frac(dn_touch):.1%}  either={frac(any_touch):.1%}")
    for bname in ["oversold","overbought","mid"]:
        arr=cond.get(bname,[])
        if len(arr)<50: continue
        print(f"  z24 {bname:>10} n={len(arr):5d}: touch+={frac([a[0] for a in arr]):.1%} touch-={frac([a[1] for a in arr]):.1%} either={frac([a[3] for a in arr]):.1%} avg 1h ret={sum(a[2] for a in arr)/len(arr)*100:+.3f}%")
    for key in ["z24","rz","vz","mfi"]:
        c1=pearson(feats[key],tg[(key,"r1")]); c24=pearson(feats[key],tg[(key,"r24")]); c168=pearson(feats[key],tg[(key,"r168")])
        print(f"  corr({key:>4}): 1h {c1:+.4f} | 24h {c24:+.4f} | 168h {c168:+.4f}")
