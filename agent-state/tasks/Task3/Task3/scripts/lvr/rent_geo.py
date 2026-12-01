#!/usr/bin/env python3
# 租盤路段座標（Nominatim bounded，快取 geo_cache.json）→ rent_road_geo.json
import json, time, os, urllib.request, urllib.parse
pool=json.load(open('/home/kevin/.hermes/cache/scratch/rent_pool.json'))
CK='/home/kevin/.hermes/cache/scratch/geo_cache.json'
cache=json.load(open(CK)) if os.path.exists(CK) else {}
def geo(q):
    if q in cache: return cache[q]
    time.sleep(1.2)
    u='https://nominatim.openstreetmap.org/search?'+urllib.parse.urlencode(
        {'q':q,'format':'json','limit':1,'viewbox':'120.0,22.55,120.55,23.05','bounded':1,'countrycodes':'tw'})
    req=urllib.request.Request(u,headers={'User-Agent':'hermes-property-scan/1.0'})
    try: d=json.loads(urllib.request.urlopen(req,timeout=20).read())
    except Exception: return None
    r=[float(d[0]['lat']),float(d[0]['lon'])] if d else None
    cache[q]=r
    return r
roads=set()
for dist,d in pool.items():
    for c in d.values():
        if c.get('road'): roads.add((dist,c['road']))
print('unique roads',len(roads),flush=True)
G='/home/kevin/.hermes/cache/scratch/rent_road_geo.json'
g=json.load(open(G)) if os.path.exists(G) else {}
n=0
for dist,road in sorted(roads):
    k=dist+'|'+road
    if k in g: continue
    base=road.split('巷')[0].split('段')[0]
    pt=geo(f'高雄市{dist}{base}') or geo(f'{base} {dist} 高雄市')
    g[k]=pt; n+=1
    if n%40==0:
        json.dump(cache,open(CK,'w')); json.dump(g,open(G,'w'),ensure_ascii=False)
        print('geocoded',n,flush=True)
json.dump(cache,open(CK,'w')); json.dump(g,open(G,'w'),ensure_ascii=False)
ok=sum(1 for v in g.values() if v)
print('DONE roads',len(g),'ok',ok)
