#!/usr/bin/env python3
# v3 微調：O4 換燕巢山坡農地（增加山坡地類）＋ 目標定位（Photon 快、bbox 過濾）→ ks_geo_v3.json
import json, re, time, urllib.request, urllib.parse, os
T=json.load(open('/home/kevin/.hermes/cache/scratch/ks_targets_v3.json'))
l=json.load(open('/home/kevin/.hermes/cache/scratch/ks_land_parsed.json'))
sw=[r for r in l if '山坡休閒農地' in (r.get('title') or '')]
if sw: T['LO'][3]=sw[0]; print('O4 swapped ->', sw[0]['dist'], sw[0]['price'],'萬')
json.dump(T,open('/home/kevin/.hermes/cache/scratch/ks_targets_v3.json','w'),ensure_ascii=False,indent=1)

CK='/home/kevin/.hermes/cache/scratch/geo_cache.json'
cache=json.load(open(CK)) if os.path.exists(CK) else {}
def inbb(p): return p and 22.4<=p[0]<=23.2 and 119.9<=p[1]<=120.95
def photon(q):
    u='https://photon.komoot.io/api/?'+urllib.parse.urlencode({'q':q,'limit':1,'lat':22.7,'lon':120.3})
    req=urllib.request.Request(u,headers={'User-Agent':'hermes-property-scan/1.0'})
    try: d=json.loads(urllib.request.urlopen(req,timeout=15).read())
    except Exception: return None
    f=d.get('features') or []
    if not f: return None
    lon,lat=f[0]['geometry']['coordinates']
    return [lat,lon,(f[0].get('properties') or {}).get('name','')]
def nom(q):
    u='https://nominatim.openstreetmap.org/search?'+urllib.parse.urlencode(
        {'q':q,'format':'json','limit':1,'viewbox':'120.0,22.55,120.55,23.05','bounded':1,'countrycodes':'tw'})
    req=urllib.request.Request(u,headers={'User-Agent':'hermes-property-scan/1.0'})
    try: d=json.loads(urllib.request.urlopen(req,timeout=20).read())
    except Exception: return None
    return [float(d[0]['lat']),float(d[0]['lon']),d[0].get('display_name','')] if d else None
def geocode(q):
    if q in cache and cache[q]: return cache[q]
    r=photon(q); time.sleep(0.5)
    if not inbb(r): r=nom(q)
    cache[q]=r if inbb(r) else None
    return cache[q]
G2=json.load(open('/home/kevin/.hermes/cache/scratch/ks_geo_v2.json'))
out={'fac':G2['fac'],'H':[],'LB':[],'LO':[]}
def tquery(r,kind):
    dist=r['dist']
    if kind=='H':
        road=re.sub(r'(\d+巷)(\d+弄).*$','\\1',r.get('road') or '')
        return f"高雄市{dist}{road}" if road else f"高雄市{dist}"
    m=re.search(r'([\u4e00-\u9fa5]{2,6}(?:路|街|大道))', r.get('title') or '')
    return f"高雄市{dist}{m.group(1)}" if m else f"高雄市{dist}"
for kind in ('H','LB','LO'):
    for r in T[kind]:
        q=tquery(r,kind); g=geocode(q)
        out[kind].append({**r,'geo_q':q,'geo':g})
        print(kind, r['dist'], q, '->', (round(g[0],4),round(g[1],4)) if g else 'FAIL', flush=True)
json.dump(out,open('/home/kevin/.hermes/cache/scratch/ks_geo_v3.json','w'),ensure_ascii=False,indent=1)
json.dump(cache,open(CK,'w'),ensure_ascii=False)
print('saved')
