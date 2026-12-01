# 除錯：信義 27 件套房定位結果與距離
import json, os, sys, urllib.parse, requests, time
sys.path.insert(0, os.path.expanduser('~/Task5/scripts/t5a4b'))
import geolib2 as G
rows = [json.loads(l) for l in open(os.path.expanduser('~/Task3/data/sinyi/台北市_rent.jsonl'), encoding='utf-8')]
su = [r for r in rows if '套房' in (str(r.get('title') or '') + str(r.get('address') or '')) and (r.get('ping') or 99) <= 10]
for r in su:
    addr = str(r.get('address') or '')
    g = G.geo(addr)
    src = 'geolib'
    lat = lng = None
    if g and g[0] is not None: lat, lng = g[0], g[1]
    else:
        try:
            j = requests.get('https://photon.komoot.io/api/?limit=1&q=' + urllib.parse.quote(addr), timeout=15, headers={'User-Agent': 'hermes-scan'}).json()
            fs = j.get('features') or []
            if fs:
                lng, lat = fs[0]['geometry']['coordinates']
                src = 'photon:' + str((fs[0]['properties'] or {}).get('type'))
        except Exception as e:
            src = 'photonERR'
        time.sleep(0.3)
    d = round(G.dist(lat, lng)) if lat else None
    print(f"{r['code']} {r.get('district')} {addr[:24]} -> {src} {lat},{lng} d={d}")
