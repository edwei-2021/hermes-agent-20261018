#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# v4 選標（台南）：台積電善化主廠＋安定18廠 5km 特別類＝房屋(限大樓/華廈/透天)5＋土地(任意型)5；
# 一般類＝房屋(不限型態含公寓)10＋建地5＋其他土地5。台積電類已選者不重複進一般類。
import json, statistics, re, collections, math, time, os, urllib.request, urllib.parse

S='/home/kevin/.hermes/cache/scratch/'
h=json.load(open(S+'tn_house_parsed.json'))
l=json.load(open(S+'tn_land_parsed.json'))
RG=json.load(open(S+'tn_road_geo.json'))
DG=json.load(open(S+'tn_detail_geo.json')) if os.path.exists(S+'tn_detail_geo.json') else {}
TSITES=[(23.1161618,120.2743407),(23.1222381,120.2372620)]  # 台積電台南：南科善化主廠＋安定18廠區（任務指定座標）

def hav(a,b):
    p=math.pi/180
    x=math.sin((b[0]-a[0])*p/2)**2+math.cos(a[0]*p)*math.cos(b[0]*p)*math.sin((b[1]-a[1])*p/2)**2
    return 2*6371*math.asin(math.sqrt(x))
def tsmc_km(p): return min(hav(p,t) for t in TSITES)

def pt_of(v):
    if isinstance(v,(list,tuple)) and len(v)>=2 and isinstance(v[0],float): return (v[0],v[1])
    return None
def road_pt(dist,road):
    base=re.sub(r'\d+巷.*$','',road or '')
    return pt_of(RG.get(f'{dist}|{base}')) or pt_of(RG.get(f'{dist}|{road}'))

DCENT=json.load(open(S+'tn_dist_cent.json'))
def dist_cent(dist): return pt_of(DCENT.get(dist))

PCACHE={}
PCFILE=S+'tn_photon_cache.json'
try: PCACHE=json.load(open(PCFILE))
except Exception: pass
def photon(q):
    if q in PCACHE: return PCACHE[q]
    url='https://photon.komoot.io/api/?'+urllib.parse.urlencode({'q':q,'lat':23.0,'lon':120.2,'limit':1})
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'hermes-research/1.0'})
        d=json.load(urllib.request.urlopen(req,timeout=15))
        f=d.get('features') or []
        r=None
        if f:
            lon,lat=f[0]['geometry']['coordinates']
            if 22.8<=lat<=23.4 and 119.8<=lon<=120.6: r=(lat,lon)
    except Exception: r=None
    PCACHE[q]=r; time.sleep(0.35); return r

def house_pt(r):
    p=pt_of(DG.get(r.get('url') or ''))
    if p: return p
    p=road_pt(r['dist'], r.get('road') or '')
    if p: return p
    base=re.sub(r'\d+巷.*$','',r.get('road') or '')
    if len(base)>=2:
        p=photon(f'台南市{r["dist"]}{base}')
        if p: return p
    return dist_cent(r['dist'])

OKT={'電梯大樓','住宅大樓','華廈','透天厝'}
def sane(r): return r.get('unit') and 1.5<=r['unit']<=150
med_all=collections.defaultdict(list); med_okt=collections.defaultdict(list)
for r in h:
    if sane(r) and r.get('type'):
        med_all[r['dist']].append(r['unit'])
        if r['type'] in OKT: med_okt[r['dist']].append(r['unit'])
MEDA={k:statistics.median(v) for k,v in med_all.items()}
MEDO={k:statistics.median(v) for k,v in med_okt.items()}

def age(r):
    try: return int(r.get('yr') or 0)
    except: return 0

DC={d:dist_cent(d) for d in MEDA}
near={d:tsmc_km(c) for d,c in DC.items() if c}
cand_d={d for d,km in near.items() if km<=8.0}
print('districts centroid<=8km:', sorted((round(km,1),d) for d,km in near.items() if d in cand_d))

hc=[]
for r in h:
    if not sane(r) or r['price']>2000 or not r.get('type') or age(r)>=50: continue
    hc.append(r)

# --- 台積電類房屋：OKT 型、路段點距任一廠<=5km ---
tpool=[]
for r in hc:
    if r['type'] not in OKT or r['dist'] not in cand_d: continue
    p=house_pt(r)
    if not p: continue
    km=tsmc_km(p)
    if km<=5.0:
        med=MEDO.get(r['dist']) or MEDA.get(r['dist'])
        if not med: continue
        tpool.append({**r,'pt':p,'tsmc_km':round(km,2),'med':round(med,1),'disc':1-r['unit']/med})
tpool.sort(key=lambda r:-r['disc'])
seen=set(); TH=[]; cnt=collections.Counter()
for r in tpool:
    k=(r['dist'],r.get('road'),r['price'],r['ping'])
    if k in seen or cnt[r['dist']]>=3: continue
    seen.add(k); cnt[r['dist']]+=1; TH.append(r)
    if len(TH)==5: break
print('TSMC house pool:',len(tpool),'picked',len(TH))

# --- 土地分類 ---
BUILD=re.compile(r'建地|建築地|住宅用地|都市土地|基地')
OTHER=re.compile(r'農|田|旱|林|山坡|牧|果園|竹|茶|雜木|耕地')
BAD=re.compile(r'持分|共有|分割|繼承|車位|墓|靈堂|廣告|道路用地|公設')
def lclass(t):
    if BAD.search(t): return None
    if OTHER.search(t): return 'O'
    if BUILD.search(t): return 'B'
    return None
def ltype(t):
    ti=t.get('title') or ''
    if '山坡' in ti or '坡地' in ti: return '山坡地'
    if '林' in ti and '農' not in ti: return '林地'
    if re.search(r'農|田|旱|牧|果園|竹|茶',ti): return '農地'
    return '建地'
lb=[]; lo=[]
for r in l:
    if not r.get('unit') or r['price']>1500 or not r.get('ping'): continue
    if abs(r['unit']*r['ping']-r['price'])/r['price']>0.15: continue
    c=lclass(r.get('title') or '')
    if not c: continue
    (lb if c=='B' else lo).append(r)
def lmed(rows):
    m=collections.defaultdict(list)
    for r in rows:
        if r.get('unit'): m[r['dist']].append(r['unit'])
    return {k:statistics.median(v) for k,v in m.items()}
MB=lmed(lb); MO=lmed(lo)
lall=lb+lo
tl=[]
for r in lall:
    c=dist_cent(r['dist'])
    if not c: continue
    km=tsmc_km(c)
    if km<=5.5:
        med=(MB if lclass(r['title'])=='B' else MO).get(r['dist'])
        if not med: continue
        tl.append({**r,'tsmc_km':round(km,2),'med':round(med,1),'disc':1-r['unit']/med,'cls':lclass(r['title'])})
tl.sort(key=lambda r:-r['disc'])
cnt=collections.Counter(); TL=[]; seenL=set()
for r in tl:
    k=(r['dist'],r['price'],r['ping'])
    if k in seenL or cnt[r['dist']]>=2: continue
    seenL.add(k); cnt[r['dist']]+=1; TL.append(r)
    if len(TL)==5: break
print('TSMC land pool:',len(tl),'picked',len(TL))

# --- 一般類房屋：不限型態，排除 TH ---
thk={(r['dist'],r.get('road'),r['price'],r['ping']) for r in TH}
gc2=[]
for r in hc:
    k=(r['dist'],r.get('road'),r['price'],r['ping'])
    if k in thk: continue
    med=MEDA.get(r['dist'])
    if not med: continue
    gc2.append({**r,'med':round(med,1),'disc':1-r['unit']/med,
                'flags':([f'屋齡{age(r)}年'] if age(r)>=40 else [])})
gc2.sort(key=lambda r:-r['disc'])
cnt=collections.Counter(); H=[]; seen=set()
for r in gc2:
    k=(r['dist'],r.get('road'),r['price'],r['ping'])
    if k in seen or cnt[r['dist']]>=3: continue
    seen.add(k); cnt[r['dist']]+=1; H.append(r)
    if len(H)==10: break

# --- 一般類土地：建地5＋其他5，排除 TL ---
tlk={(r['dist'],r['price'],r['ping']) for r in TL}
def pick(rows,meds,n):
    cand=[{**r,'med':round(meds[r['dist']],1),'disc':1-r['unit']/meds[r['dist']]}
          for r in rows if r['dist'] in meds and (r['dist'],r['price'],r['ping']) not in tlk]
    cand.sort(key=lambda r:-r['disc'])
    cnt=collections.Counter(); out=[]
    for r in cand:
        if cnt[r['dist']]>=2: continue
        cnt[r['dist']]+=1; out.append(r)
        if len(out)==n: break
    return out
LB=pick(lb,MB,5); LO=pick(lo,MO,5)

def nom(q):
    url='https://nominatim.openstreetmap.org/search?'+urllib.parse.urlencode({'q':q,'format':'json','limit':1,'viewbox':'119.8,22.8,120.6,23.4','bounded':1})
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'hermes-research/1.0'})
        r=json.load(urllib.request.urlopen(req,timeout=20))
        return (float(r[0]['lat']),float(r[0]['lon'])) if r else None
    except Exception: return None

# --- 定位（報告用 geo）---
for r in TH+H:
    p=r.get('pt') or house_pt(r)
    if not p:
        base=re.sub(r'\d+巷.*$','',r.get('road') or r.get('name') or '')
        p=nom(f'台南市{r["dist"]}{base}') if len(base)>=2 else None
    r['geo']=[p[0],p[1],f'{r["dist"]}{r.get("road") or ""}'] if p else None
    if p and 'tsmc_km' not in r: r['tsmc_km']=round(tsmc_km(p),2)
for r in TL+LB+LO:
    c=dist_cent(r['dist'])
    r['geo']=[c[0],c[1],'台南市'+r['dist']] if c else None
    if 'tsmc_km' not in r and c: r['tsmc_km']=round(tsmc_km(c),2)

json.dump(PCACHE,open(PCFILE,'w'))
FAC=json.load(open(S+'tn_fac.json'))
out={'TH':TH,'H':H,'TL':TL,'LB':LB,'LO':LO,'fac':FAC,'tsmc':list(TSITES)}
json.dump(out,open(S+'tn_geo_v4.json','w'),ensure_ascii=False,indent=1)
miss=[r for r in TH+H if not r.get('geo')]
print('TH:',[(r['dist'],r['type'],r['price'],r.get('tsmc_km')) for r in TH])
print('TL:',[(r['dist'],ltype(r),r['price'],r.get('tsmc_km')) for r in TL])
print('H:',[(r['dist'],r['type'],r['price'],r.get('tsmc_km')) for r in H])
print('LB:',[(r['dist'],r['price']) for r in LB]); print('LO:',[(r['dist'],r['price']) for r in LO])
print('missing geo:',len(miss))
