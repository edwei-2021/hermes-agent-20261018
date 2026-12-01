#!/usr/bin/env python3
# 平行地理編碼 worker B：Photon (komoot) 鏡像，反向處理，寫 rent_road_geo_b.json
import json, time, os, urllib.request, urllib.parse
pool=json.load(open('/home/kevin/.hermes/cache/scratch/rent_pool.json'))
A='/home/kevin/.hermes/cache/scratch/rent_road_geo.json'
G='/home/kevin/.hermes/cache/scratch/rent_road_geo_b.json'
g=json.load(open(G)) if os.path.exists(G) else {}
roads=set()
for dist,d in pool.items():
    for c in d.values():
        if c.get('road'): roads.add((dist,c['road']))
def photon(q):
    u='https://photon.komoot.io/api/?'+urllib.parse.urlencode({'q':q,'limit':1,'lat':22.7,'lon':120.3})
    req=urllib.request.Request(u,headers={'User-Agent':'hermes-property-scan/1.0'})
    try: d=json.loads(urllib.request.urlopen(req,timeout=15).read())
    except Exception: return None
    f=(d.get('features') or [])
    if not f: return None
    lon,lat=f[0]['geometry']['coordinates']
    disp=(f[0].get('properties') or {}).get('name','')
    return [lat,lon]
n=0
for dist,road in sorted(roads,reverse=True):
    k=dist+'|'+road
    if k in g: continue
    try: a=json.load(open(A))
    except Exception: a={}
    if k in a and a[k]: continue
    base=road.split('巷')[0].split('段')[0]
    pt=photon(f'{base} {dist} 高雄市')
    g[k]=pt; n+=1
    if n%30==0:
        json.dump(g,open(G,'w'),ensure_ascii=False)
        print('B geocoded',n,flush=True)
    time.sleep(0.55)
json.dump(g,open(G,'w'),ensure_ascii=False)
print('B DONE',len(g),'ok',sum(1 for v in g.values() if v))
