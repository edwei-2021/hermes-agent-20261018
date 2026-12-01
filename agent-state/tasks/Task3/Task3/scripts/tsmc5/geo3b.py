# road geocode v2: Nominatim structured → geo3a.json (merge)
import json, os, time, urllib.request, urllib.parse
B = os.path.expanduser('~/.hermes/cache/scratch/tsmc5')
GC = f'{B}/geo3a.json'
geo = json.load(open(GC)) if os.path.exists(GC) else {}
need = json.load(open(f'{B}/need_geo3a.json'))
VB = {'台南市': '119.9,22.8,120.5,23.45', '高雄市': '120.1,22.6,120.9,23.15'}
UA = {'User-Agent': 'hermes-property-research/1.0'}

def nom(road, dist, city):
    p = {'q': f'{city}{dist}{road}', 'format': 'jsonv2', 'limit': 1,
         'accept-language': 'zh-TW', 'viewbox': VB[city], 'bounded': '1', 'addressdetails': '0'}
    req = urllib.request.Request('https://nominatim.openstreetmap.org/search?' + urllib.parse.urlencode(p), headers=UA)
    try:
        d = json.loads(urllib.request.urlopen(req, timeout=20).read())
    except Exception:
        return 'ERR'
    return [float(d[0]['lat']), float(d[0]['lon'])] if d else None

def nom2(road, dist, city):
    # 去路段字再搜一次
    r2 = road
    for suf in ('一段', '二段', '三段', '四段', '五段', '六段'):
        r2 = r2.replace(suf, '')
    if r2 == road: return None
    p = {'q': f'{city}{dist}{r2}', 'format': 'jsonv2', 'limit': 1, 'accept-language': 'zh-TW', 'viewbox': VB[city]}
    req = urllib.request.Request('https://nominatim.openstreetmap.org/search?' + urllib.parse.urlencode(p), headers=UA)
    try:
        d = json.loads(urllib.request.urlopen(req, timeout=20).read())
    except Exception:
        return 'ERR'
    return [float(d[0]['lat']), float(d[0]['lon'])] if d else None

n = miss = 0
for city, dist, road in need:
    k = f'{city}{dist}|{road}'
    if geo.get(k): continue
    v = nom(road, dist, city)
    if v == 'ERR':
        time.sleep(4); v = nom(road, dist, city)
    if not v or v == 'ERR':
        v2 = nom2(road, dist, city)
        if v2 and v2 != 'ERR': v = v2
    if not v or v == 'ERR':
        v = None; miss += 1
    geo[k] = v
    n += 1
    if n % 40 == 0:
        json.dump(geo, open(GC, 'w'), ensure_ascii=False)
        print('geo', n, 'miss', miss, flush=True)
    time.sleep(1.15)
json.dump(geo, open(GC, 'w'), ensure_ascii=False)
print('GEO2 DONE', sum(1 for v in geo.values() if v), '/', len(geo))
