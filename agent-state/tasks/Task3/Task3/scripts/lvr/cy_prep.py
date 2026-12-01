#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 嘉義 prep：parsed jsonl→json、rent_pool 巢狀化、區中心、路段定位、設施座標
import json, re, time, os, math, urllib.request, urllib.parse

S = '/home/kevin/.hermes/cache/scratch/'
COUNTY = {'太保市': '嘉義縣', '朴子市': '嘉義縣', '水上鄉': '嘉義縣', '鹿草鄉': '嘉義縣', '大埔鄉': '嘉義縣'}
def pre(d): return COUNTY.get(d, '嘉義市')

# 1) parsed
h = [json.loads(x) for x in open(S + 'cy_house_591.jsonl')]
l = [json.loads(x) for x in open(S + 'cy_land_591.jsonl')]
json.dump(h, open(S + 'cy_house_parsed.json', 'w'), ensure_ascii=False)
json.dump(l, open(S + 'cy_land_parsed.json', 'w'), ensure_ascii=False)
print('house', len(h), 'land', len(l))

# 2) rent pool nested（排除非住宅租盤）
POOL = {}
BADR = {'車位', '店面', '辦公室'}
for x in open(S + 'cy_rent_pool.jsonl'):
    r = json.loads(x)
    if r.get('type') in BADR: continue
    POOL.setdefault(r['dist'], {})[r['key']] = {'road': r.get('road') or '', 'fullroad': pre(r['dist']) + r['dist'] + (r.get('road') or ''),
                                                'ping': r.get('ping'), 'rent': r.get('rent'),
                                                'lay': r.get('type') or '', 'txt': ''}
json.dump(POOL, open(S + 'cy_rent_pool.json', 'w'), ensure_ascii=False)
print('pool', sum(len(v) for v in POOL.values()))

def nom(q, bounded=1):
    url = 'https://nominatim.openstreetmap.org/search?' + urllib.parse.urlencode(
        {'q': q, 'format': 'json', 'limit': 1, 'viewbox': '119.9,23.3,120.95,23.85', 'bounded': bounded})
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'hermes-research/1.0'})
        r = json.load(urllib.request.urlopen(req, timeout=20))
        return (float(r[0]['lat']), float(r[0]['lon'])) if r else None
    except Exception: return None

PCACHE = {}
PF = S + 'cy_photon_cache.json'
if os.path.exists(PF): PCACHE = json.load(open(PF))
def photon(q):
    if q in PCACHE: return PCACHE[q]
    url = 'https://photon.komoot.io/api/?' + urllib.parse.urlencode({'q': q, 'lat': 23.47, 'lon': 120.45, 'limit': 1})
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'hermes-research/1.0'})
        d = json.load(urllib.request.urlopen(req, timeout=15))
        f = d.get('features') or []
        r = None
        if f:
            lon, lat = f[0]['geometry']['coordinates']
            if 23.3 <= lat <= 23.85 and 119.9 <= lon <= 120.95: r = [lat, lon]
    except Exception: r = None
    PCACHE[q] = r; time.sleep(0.35); return r

# 3) district centroids
DC = {}
DF = S + 'cy_dist_cent.json'
if os.path.exists(DF): DC = json.load(open(DF))
for d in sorted({r['dist'] for r in h} | {r['dist'] for r in l} | set(POOL)):
    if DC.get(d): continue
    p = nom(pre(d) + d) or photon(pre(d) + d)
    if p: DC[d] = [p[0], p[1]]
    print('cent', d, DC.get(d))
json.dump(DC, open(DF, 'w'), ensure_ascii=False)

# 4) road geo（房屋路段）
RG = {}
RF = S + 'cy_road_geo.json'
if os.path.exists(RF): RG = json.load(open(RF))
todo = set()
for r in h:
    base = re.sub(r'\d+巷.*$', '', r.get('road') or '')
    if len(base) >= 2: todo.add((r['dist'], base))
for dist, base in sorted(todo):
    k = f'{dist}|{base}'
    if k in RG: continue
    p = photon(f'{pre(dist)}{dist}{base}')
    RG[k] = p if p else None
json.dump(RG, open(RF, 'w'), ensure_ascii=False)
json.dump(PCACHE, open(PF, 'w'), ensure_ascii=False)
print('roads', len(RG), 'hit', sum(1 for v in RG.values() if v))

# 5) facilities
FAC = {'台積電嘉義廠(嘉義科學園區)': [23.4759419, 120.3106523, '嘉義縣太保市/朴子市 嘉義科學園區（台積電2.5奈米廠，任務指定座標）']}
FF = S + 'cy_fac.json'
if os.path.exists(FF): FAC.update(json.load(open(FF)))
for name, q in [('高鐵嘉義站', '高鐵嘉義站'), ('嘉義車站', '嘉義車站 嘉義市'),
                ('嘉義航空站', '嘉義航空站'), ('故宮南院', '國立故宮博物院南部院區'),
                ('阿里山森林鐵路北門車站', '阿里山森林鐵路 北門車站 嘉義市')]:
    if name in FAC: continue
    p = nom(q)
    if p: FAC[name] = [p[0], p[1], q + '（OSM 匹配）']
    print('fac', name, p)
json.dump(FAC, open(FF, 'w'), ensure_ascii=False)
print('DONE')
