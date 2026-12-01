#!/usr/bin/env python3
import json, urllib.request, urllib.parse, time
G=json.load(open('/home/kevin/.hermes/cache/scratch/ks_geo_v2.json'))
def overpass(q):
    url='https://overpass-api.de/api/interpreter'
    data=urllib.parse.urlencode({'data':q}).encode()
    req=urllib.request.Request(url, data=data, headers={'User-Agent':'hermes-property-research/1.0'})
    return json.load(urllib.request.urlopen(req, timeout=60))
def op(name, rx):
    q=f'[out:json][timeout:30];area["name"="高雄市"]->.a;nwr["name"~"{rx}"](area.a);out center 10;'
    try:
        els=overpass(q)['elements']
        for e in els:
            lat=e.get('lat') or (e.get('center') or {}).get('lat')
            lon=e.get('lon') or (e.get('center') or {}).get('lon')
            n=e.get('tags',{}).get('name','')
            if lat and lon and 22.5<lat<23.1 and 120.0<lon<120.9:
                print('OK', name, n, lat, lon)
                return (lat, lon, n)
        print('MISS', name, [e.get('tags',{}).get('name') for e in els][:8])
    except Exception as ex: print('ERR', name, ex)
    return None
fix={'台積電22廠(楠梓)':'台積電','臨廣產業園區(小港)':'臨廣','高雄生技園區(小港)':'生技',
     '路竹工業區':'路竹工業','中鋼(小港)':'中國鋼鐵|中鋼','南科高雄園區(楠梓)':'高雄科學園區'}
for name,rx in fix.items():
    time.sleep(2)
    r=op(name, rx)
    if r: G['fac'][name]=r
# land road regex fixes
import re
T=json.load(open('/home/kevin/.hermes/cache/scratch/ks_targets_v2.json'))
def geocode(q):
    p=urllib.parse.urlencode({'q':q,'format':'jsonv2','limit':1,'accept-language':'zh-TW','viewbox':'120.05,22.65,120.85,23.05'})
    req=urllib.request.Request('https://nominatim.openstreetmap.org/search?'+p, headers={'User-Agent':'hermes-property-research/1.0'})
    d=json.load(urllib.request.urlopen(req, timeout=20))
    time.sleep(1.15)
    if d: return (float(d[0]['lat']), float(d[0]['lon']), d[0]['display_name'])
    return None
manual={'鼓山區':'高雄市鼓山區','鳳山區':'高雄市鳳山區黃埔路','楠梓區':'高雄市楠梓區'}
for r in G['L']:
    if not r.get('geo') or not (22.5<r['geo'][0]<23.1 and 120.0<r['geo'][1]<120.9):
        q=manual.get(r['dist'], f"高雄市{r['dist']}")
        g=geocode(q)
        print('LAND FIX', r['dist'], q, '->', g[:2] if g else None)
        if g: r['geo']=g; r['geo_q']=q
json.dump(G, open('/home/kevin/.hermes/cache/scratch/ks_geo_v2.json','w'), ensure_ascii=False, indent=1)
print('done')
