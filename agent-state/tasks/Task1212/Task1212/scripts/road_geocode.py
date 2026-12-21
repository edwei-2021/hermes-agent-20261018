import json, time, urllib.request, urllib.parse, math, re, os

CENTER = (24.8157103, 120.9695974)  # 水田街206巷 OSM center

def dist_m(lat, lon):
    dx = (lon - CENTER[1]) * 111320 * math.cos(math.radians(CENTER[0]))
    dy = (lat - CENTER[0]) * 110574
    return math.hypot(dx, dy)

def photon(q):
    url = 'https://photon.komoot.io/api/?' + urllib.parse.urlencode({'q': q, 'lang': 'zh-TW'})
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        d = json.loads(urllib.request.urlopen(req, timeout=12).read())
        return d.get('features', [])
    except Exception as e:
        return None

def geocode_road(name, city_pref='新竹市'):
    for t in range(3):
        feats = photon(city_pref + name)
        if feats is None:
            time.sleep(1 + t); continue
        for ft in feats:
            lon, lat = ft['geometry']['coordinates']
            if 24.75 < lat < 24.90 and 120.90 < lon < 121.03:
                return (lat, lon)
        return None
    return None

roads = json.load(open('/home/kevin/Task1212/data/lvr_roads.json'))
for extra in ['/home/kevin/Task1212/data/rent_roads.json']:
    import os.path
    if os.path.exists(extra):
        roads = sorted(set(roads) | set(json.load(open(extra))))
OUTP = '/home/kevin/Task1212/data/road_geo.json'
geo = {}
if os.path.exists(OUTP):
    geo = json.load(open(OUTP))
todo = [r for r in roads if r not in geo]
print('roads', len(roads), 'todo', len(todo), flush=True)
n = 0
for road in todo:
    g = geocode_road(road)
    if g:
        d = dist_m(*g)
        geo[road] = {'lat': g[0], 'lon': g[1], 'd_m': round(d)}
    else:
        geo[road] = None
    n += 1
    if n % 25 == 0:
        print('progress', n, flush=True)
        json.dump(geo, open(OUTP, 'w'), ensure_ascii=False)
    time.sleep(0.35)

with open(OUTP, 'w') as f:
    json.dump(geo, f, ensure_ascii=False)
geo = {k: v for k, v in geo.items() if v}
inr = sorted([(v['d_m'], k) for k, v in geo.items() if v['d_m'] <= 1100])
print('geocoded roads:', len(geo), 'within 1100m:', len(inr))
for d, k in inr:
    print(d, k)
