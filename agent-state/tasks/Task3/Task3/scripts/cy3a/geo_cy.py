# 路段定位 v1 (嘉義縣市): Nominatim structured+viewbox → geo_cy.json {市+區|路段:[lat,lon]}
import json, os, time, urllib.request, urllib.parse
B = os.path.expanduser('~/.hermes/cache/scratch/cy3a')
GC = f'{B}/geo_cy.json'
geo = json.load(open(GC)) if os.path.exists(GC) else {}
need = json.load(open(f'{B}/need_geo_cy.json'))
VB = {'嘉義市': '119.95,23.35,120.65,23.85', '嘉義縣': '119.95,23.35,120.65,23.85'}
UA = {'User-Agent': 'hermes-property-research/1.0'}

def nom(q, city, bounded=True):
    p = {'q': q, 'format': 'jsonv2', 'limit': 1, 'accept-language': 'zh-TW',
         'viewbox': VB[city], 'bounded': '1' if bounded else '0'}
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
    v = nom(f'{city}{dist}{road}', city)
    if v == 'ERR':
        time.sleep(4); v = nom(f'{city}{dist}{road}', city)
    if not v or v == 'ERR':
        r2 = road
        for suf in ('一段', '二段', '三段', '四段', '五段', '六段'):
            r2 = r2.replace(suf, '')
        if r2 != road:
            v = nom(f'{city}{dist}{r2}', city)
            if v == 'ERR': v = None
    if not v or v == 'ERR':
        v = nom(f'{dist}{road}', city, bounded=False)
        if v == 'ERR': v = None
    if v: n += 1
    else:
        miss += 1; v = None
    geo[k] = v
    if (n + miss) % 25 == 0:
        json.dump(geo, open(GC, 'w'), ensure_ascii=False)
        print(f'{n+miss}/{len(need)} ok={n} miss={miss}', flush=True)
    time.sleep(1.05)
json.dump(geo, open(GC, 'w'), ensure_ascii=False)
print(f'DONE need={len(need)} ok={n} miss={miss} cached={len(geo)}')
