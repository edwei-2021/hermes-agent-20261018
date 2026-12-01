#!/usr/bin/env python3
# v3 選標：房屋限大樓/華廈/透天；土地分「建地5筆」＋「其他土地(農/林/山坡/牧等)5筆」
import json, statistics, re, collections
h=json.load(open('/home/kevin/.hermes/cache/scratch/ks_house_parsed.json'))
l=json.load(open('/home/kevin/.hermes/cache/scratch/ks_land_parsed.json'))

# --- 房屋：大樓/華廈/透天，<=2000萬，屋齡<50 ---
OKT={'電梯大樓','住宅大樓','華廈','透天厝'}
mh=collections.defaultdict(list)
for r in h:
    if r.get('unit') and r.get('type') in OKT: mh[r['dist']].append(r['unit'])
MEDH={k:statistics.median(v) for k,v in mh.items()}
hs=[]
for r in h:
    if not r.get('unit') or r['price']>2000 or r.get('type') not in OKT: continue
    try: yr=int(r.get('yr') or 0)
    except: yr=0
    if yr>=50: continue
    med=MEDH.get(r['dist'])
    if not med: continue
    hs.append({**r,'med':round(med,1),'disc':1-r['unit']/med,'flags':([f'屋齡{yr}年'] if yr>=40 else [])})
hs.sort(key=lambda r:-r['disc'])
cnt=collections.Counter(); H=[]; seen=set()
for r in hs:
    key=(r['dist'], r.get('road'), r['price'], r['ping'])
    if key in seen: continue
    if cnt[r['dist']]>=3: continue
    seen.add(key); cnt[r['dist']]+=1; H.append(r)
    if len(H)==10: break

# --- 土地分類 ---
BUILD=re.compile(r'建地|建築地|住宅用地|都市土地|基地')
OTHER=re.compile(r'農|田|旱|林|山坡|牧|果園|竹|茶|雜木|耕地')
BAD=re.compile(r'持分|共有|分割|繼承|車位|墓|靈堂|廣告|道路用地|公設')
def lclass(t):
    if BAD.search(t): return None
    if OTHER.search(t): return 'O'      # 農/林/山坡優先於建（山坡建地歸其他）
    if BUILD.search(t): return 'B'
    return None
lb=[]; lo=[]
for r in l:
    if not r.get('unit') or r['price']>1500 or not r.get('ping'): continue
    if abs(r['unit']*r['ping']-r['price'])/r['price']>0.15: continue
    c=lclass(r.get('title') or '')
    if not c: continue
    (lb if c=='B' else lo).append(r)
def pick(rows,n):
    m=collections.defaultdict(list)
    for r in rows:
        if r.get('unit'): m[r['dist']].append(r['unit'])
    med={k:statistics.median(v) for k,v in m.items()}
    cand=[{**r,'med':round(med[r['dist']],1),'disc':1-r['unit']/med[r['dist']]} for r in rows if r['dist'] in med]
    cand.sort(key=lambda r:-r['disc'])
    cnt=collections.Counter(); out=[]
    for r in cand:
        if cnt[r['dist']]>=2: continue
        cnt[r['dist']]+=1; out.append(r)
        if len(out)==n: break
    return out
LB=pick(lb,5); LO=pick(lo,5)
json.dump({'H':H,'LB':LB,'LO':LO}, open('/home/kevin/.hermes/cache/scratch/ks_targets_v3.json','w'), ensure_ascii=False, indent=1)
print('pool: build',len(lb),'other',len(lo))
for r in H: print('H',r['dist'],r['price'],'萬',r['ping'],'坪',r['unit'],'萬/坪 折',f"{r['disc']*100:.0f}%",r['type'],r.get('road',''))
for r in LB: print('B',r['dist'],r['price'],'萬',r['ping'],'坪',r['unit'],'萬/坪 折',f"{r['disc']*100:.0f}%",(r.get('title') or '')[:26])
for r in LO: print('O',r['dist'],r['price'],'萬',r['ping'],'坪',r['unit'],'萬/坪 折',f"{r['disc']*100:.0f}%",(r.get('title') or '')[:26])
