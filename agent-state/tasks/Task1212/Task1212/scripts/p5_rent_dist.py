import json, re, math, os
WS = '/home/kevin/.hermes/cache/browser-use/workspace/20261204_004449_550a8851'
CENTER = (24.8157103, 120.9695974)
geo = json.load(open('/home/kevin/Task1212/data/road_geo.json'))
geo = {k: v for k, v in geo.items() if v}

kind2 = set()
for l in open(WS + '/rent_kind2.jsonl'):
    kind2.add(json.loads(l)['id'])
kind3 = set()
for l in open(WS + '/rent_kind3.jsonl'):
    kind3.add(json.loads(l)['id'])
print('kind2 set', len(kind2), 'kind3 set', len(kind3))

rows = json.load(open('/home/kevin/Task1212/data/rent_591.json'))
def dist_m(lat, lon):
    return math.hypot((lat - CENTER[0]) * 111000, (lon - CENTER[1]) * 101200)

hits = []
for r in rows:
    g = geo.get(r['road'])
    if not g or g.get('d_m') is None:
        # try full addr as key fallback
        continue
    d = g['d_m']
    if d > 1050:
        continue
    typ = '獨立套房' if r['id'] in kind2 else ('分租套房' if r['id'] in kind3 else '其他')
    hits.append({**r, 'd_m': d, 'kind': typ})
hits.sort(key=lambda x: x['d_m'])
inr = [h for h in hits if h['d_m'] <= 1000]
print('rent hits <=1050:', len(hits), '<=1000:', len(inr))
import collections
print(collections.Counter(h['kind'] for h in inr))
json.dump(inr, open('/home/kevin/Task1212/data/rent_near.json', 'w'), ensure_ascii=False)
for h in inr[:12]:
    print(h['d_m'], h['kind'], h['addr'], h['ping'], h['rent'], h['id'])
