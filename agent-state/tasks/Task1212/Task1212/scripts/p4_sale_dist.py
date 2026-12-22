import json, re, math
CENTER = (24.8157103, 120.9695974)
geo = {k: v for k, v in json.load(open('/home/kevin/Task1212/data/road_geo.json')).items() if v}

def road_of(s):
    s = re.sub(r'\d+巷.*$', '', s or '')
    s = re.sub(r'(\d+弄)?\d+號?$', '', s)
    return s.strip()

rows = []
for l in open('/home/kevin/Task1212/data/sale_pool.jsonl'):
    r = json.loads(l)
    r['src'] = '591'
    r['road'] = road_of(r.get('street_name'))
    rows.append(r)
for l in open('/home/kevin/Task3/data/sinyi/新竹市_sale.jsonl'):
    r = json.loads(l)
    r['src'] = 'sinyi'
    r['road'] = road_of(r.get('street'))
    rows.append(r)
print('pool total', len(rows))

import collections
print('591 build_purpose:', collections.Counter(str(r.get('build_purpose')) for r in rows if r['src'] == '591').most_common(10))
print('sinyi build_purpose:', collections.Counter(str(r.get('build_purpose')) for r in rows if r['src'] == 'sinyi').most_common(10))

near = []
for r in rows:
    g = geo.get(r['road'])
    if not g:
        continue
    d = g['d_m']
    if d > 1000:
        continue
    near.append({'src': r['src'], 'road': r['road'], 'd_m': d,
                 'id': r.get('houseid') or r.get('code'),
                 'title': (r.get('title') or '')[:40],
                 'addr': r.get('street_name') or r.get('address'),
                 'section': r.get('section_name'),
                 'purpose': r.get('build_purpose'),
                 'ping': r.get('area') or r.get('showarea'),
                 'price': r.get('price'), 'room': r.get('room'),
                 'age': r.get('houseage')})
near.sort(key=lambda x: x['d_m'])
print('near 1km rows:', len(near))
json.dump(near, open('/home/kevin/Task1212/data/sale_near.json', 'w'), ensure_ascii=False)
cc = collections.Counter((x['src'], str(x['purpose'])) for x in near)
for k, v in sorted(cc.items(), key=lambda x: -x[1]):
    print(k, v)
