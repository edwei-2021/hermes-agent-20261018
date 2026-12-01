#!/usr/bin/env python3
# Step1v5: 補 missing geo（純路名查詢＋district 比對）
import json, os, urllib.request, urllib.parse, time
S='/home/kevin/.hermes/cache/scratch/mrt/'
GEO=S+'tpe_road_geo.json'
keys=set()
for l in open(S+'tpe_house_all.jsonl'):
    r=json.loads(l)
    if r.get('addr'): keys.add(r['dist']+'|'+r['addr'])
geo=json.load(open(GEO))
geo={k:v for k,v in geo.items() if isinstance(v,dict) and v.get('lat')}
missing=[k for k in sorted(keys) if k not in geo]
print('missing',len(missing),flush=True)
UA='Mozilla/5.0'
def photon(q):
    u='https://photon.komoot.io/api/?'+urllib.parse.urlencode({'q':q,'limit':6,'bbox':'121.40,24.90,121.75,25.20'})
    for att in range(3):
        try:
            d=json.loads(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=15).read())
            return d.get('features') or []
        except Exception:
            time.sleep(2.5)
    return []
def coord(f):
    c=(f.get('geometry') or {}).get('coordinates')
    return {'lon':c[0],'lat':c[1]} if c else None
def pick(feats,dist,name):
    if not feats: return None
    same=[f for f in feats if ((f.get('properties') or {}).get('district') or '')==dist]
    pool=same or feats
    for f in pool:
        p=f.get('properties') or {}; nm=p.get('name') or ''
        if nm==name:
            c=coord(f)
            if c: c['nm']=nm; return c
    for f in pool:
        p=f.get('properties') or {}; nm=p.get('name') or ''
        if nm and (nm in name or name in nm):
            c=coord(f)
            if c: c['nm']=nm; c['approx']=1; return c
    if same:
        c=coord(same[0])
        if c: c['nm']=((same[0].get('properties') or {}).get('name') or ''); c['approx']=1; return c
    return None
ok=fail=0
for i,k in enumerate(missing):
    dist,name=k.split('|',1)
    feats=photon(name)
    if not feats: feats=photon(dist+name)
    g=pick(feats,dist,name)
    if g: geo[k]=g; ok+=1
    else: fail+=1
    if i%20==0:
        json.dump(geo,open(GEO,'w'),ensure_ascii=False); print('prog',i,'ok',ok,'fail',fail,flush=True)
    time.sleep(1.3)
json.dump(geo,open(GEO,'w'),ensure_ascii=False)
print('DONE ok',ok,'fail',fail,'cached',len(geo))
