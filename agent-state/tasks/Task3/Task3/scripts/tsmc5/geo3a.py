# geocode 道路座標 cache → geo3a.json
import json, os, time, urllib.request, urllib.parse
D = os.path.expanduser
B = D('~/.hermes/cache/scratch/tsmc5')
GC = f'{B}/geo3a.json'
geo = json.load(open(GC)) if os.path.exists(GC) else {}
need = json.load(open(f'{B}/need_geo3a.json'))
LA = {'台南市': 23.0, '高雄市': 22.72}

def photon(q, la, lo):
    u = 'https://photon.komoot.io/api/?' + urllib.parse.urlencode({'q': q, 'limit': 1, 'lat': la, 'lon': lo})
    req = urllib.request.Request(u, headers={'User-Agent': 'hermes-property-scan/1.0'})
    try:
        d = json.loads(urllib.request.urlopen(req, timeout=15).read())
    except Exception:
        return 'ERR'
    f = d.get('features') or []
    if not f: return None
    lon, lat = f[0]['geometry']['coordinates']
    if not (21 < lat < 26 and 119 < lon < 123): return None
    return [lat, lon]

n = 0
for city, dist, road in need:
    k = f'{city}{dist}|{road}'
    if k in geo: continue
    v = photon(f'{city}{dist}{road}', LA[city], 120.25)
    while v == 'ERR':
        time.sleep(4)
        v = photon(f'{city}{dist}{road}', LA[city], 120.25)
        n += 1
        if n % 50 == 0: break
    geo[k] = v
    n += 1
    if n % 40 == 0:
        json.dump(geo, open(GC, 'w'))
        print('geo', n, flush=True)
    time.sleep(0.55)
json.dump(geo, open(GC, 'w'))
print('GEO DONE', sum(1 for v in geo.values() if v), '/', len(geo))
