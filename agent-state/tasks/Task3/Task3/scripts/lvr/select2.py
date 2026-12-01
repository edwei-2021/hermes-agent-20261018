#!/usr/bin/env python3
import json, statistics, re, collections
h=json.load(open('/home/kevin/.hermes/cache/scratch/ks_house_parsed.json'))
l=json.load(open('/home/kevin/.hermes/cache/scratch/ks_land_parsed.json'))
# district medians
mh=collections.defaultdict(list); ml=collections.defaultdict(list)
for r in h:
    if r.get('unit'): mh[r['dist']].append(r['unit'])
for r in l:
    if r.get('unit'): ml[r['dist']].append(r['unit'])
MEDH={k:statistics.median(v) for k,v in mh.items()}
MEDL={k:statistics.median(v) for k,v in ml.items()}
# houses: <=2000萬, 住宅五類, 屋齡<50
OKT={'電梯大樓','公寓','透天厝','套房','住宅大樓','華廈'}
hs=[]
for r in h:
    if not r.get('unit') or r['price']>2000 or r['type'] not in OKT: continue
    try: yr=int(r.get('yr') or 0)
    except: yr=0
    if yr>=50: continue
    med=MEDH.get(r['dist'])
    if not med: continue
    disc=1-r['unit']/med
    flags=[]
    if yr>=40: flags.append(f'屋齡{yr}年')
    fl=r.get('fl') or ''
    m=re.match(r'^(\d+)F/(\d+)F$', fl)
    if m and m.group(1)==m.group(2) and r['type']=='公寓' and int(m.group(1))>=4: flags.append('無電梯頂層')
    hs.append({**r,'med':round(med,1),'disc':disc,'flags':flags})
hs.sort(key=lambda r:-r['disc'])
cnt=collections.Counter(); H=[]; seen=set()
for r in hs:
    key=(r['dist'], r.get('road'), r['price'], r['ping'])
    if key in seen: continue
    if cnt[r['dist']]>=3: continue
    seen.add(key)
    cnt[r['dist']]+=1; H.append(r)
    if len(H)==10: break
# land: <=1500萬, 建地類, 排除農地/持分/共有
INC=re.compile(r'建地|建築地|住宅用地|都市土地|基地')
EXC=re.compile(r'農|山坡|持分|共有|分割|繼承|車位|墓|靈堂|廣告|種|道路用地|公設')
ls=[]
for r in l:
    if not r.get('unit') or r['price']>1500: continue
    t=r.get('title') or ''
    if not INC.search(t) or EXC.search(t): continue
    if not r.get('ping') or abs(r['unit']*r['ping']-r['price'])/r['price']>0.15: continue
    med=MEDL.get(r['dist'])
    if not med: continue
    ls.append({**r,'med':round(med,1),'disc':1-r['unit']/med})
ls.sort(key=lambda r:-r['disc'])
cnt=collections.Counter(); L=[]
for r in ls:
    if cnt[r['dist']]>=3: continue
    cnt[r['dist']]+=1; L.append(r)
    if len(L)==10: break
json.dump({'H':H,'L':L}, open('/home/kevin/.hermes/cache/scratch/ks_targets_v2.json','w'), ensure_ascii=False, indent=1)
for r in H: print('H', r['dist'], r['price'],'萬', r['ping'],'坪', r['unit'],'萬/坪 折', f"{r['disc']*100:.0f}%", r['type'], r.get('road',''), r['url'])
for r in L: print('L', r['dist'], r['price'],'萬', r['ping'],'坪', r['unit'],'萬/坪 折', f"{r['disc']*100:.0f}%", (r.get('title') or '')[:30], r['url'])
