# 任務3A 嘉義縣市 選取：BFF detail 全量 → 坐標(詳情頁 lat/lng) → A組獲利30（兩市合併）＋B組 AP7廠區中心3km圓內10
import json, os, re, math, time, requests, pickle, statistics
D = os.path.expanduser
B = D('~/.hermes/cache/scratch/cy3a')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0) Chrome/129', 'Referer': 'https://sale.591.com.tw/', 'Accept': 'application/json'}
TYPES = {'電梯大樓', '華廈', '透天厝'}
CY_DIST = {'東區', '西區'}
_fab = json.load(open(D('~/共同任務A/fab_bounds.json')))
_entry = _fab['嘉義市（實際位於嘉義縣太保・南科嘉義園區）']
_ap7 = _entry[0] if isinstance(_entry, list) else _entry
_AP7C = (_ap7['lat'], _ap7['lon'])  # 台積電近距定義（Ed 11-03 修訂）：AP7 中心為圓心、半徑 3km 圓
def _hav(a, b):
    p = math.pi / 180
    z = math.sin((b[0]-a[0])*p/2)**2 + math.cos(a[0]*p)*math.cos(b[0]*p)*math.sin((b[1]-a[1])*p/2)**2
    return 6371*2*math.asin(math.sqrt(z))

def city_of(dist): return '嘉義市' if dist in CY_DIST else '嘉義縣'

# ---- medians：近12月 區×型 中位數（<8筆回退全市×型→全市電梯大樓）----
b = pickle.load(open(D('~/.hermes/cache/lvr/lvr_sale_cy.pkl'), 'rb'))
TMAP = {'住宅大樓': '電梯大樓', '華廈(10層含以下有電梯)': '華廈'}
groups = {}
for r in b:
    if (r.get('_date') or '') < '2025-11-01' or not r.get('_unit'): continue
    t = TMAP.get((r.get('建物型態') or '').strip(), (r.get('建物型態') or '').strip())
    if t not in TYPES: continue
    groups.setdefault(r['_city'], {}).setdefault(f"{r['_dist']}|{t}", []).append(r['_unit'])
    groups[r['_city']].setdefault(f"市|{t}", []).append(r['_unit'])
MED = {}
for city, g in groups.items():
    dist_m = {k: round(statistics.median(v), 2) for k, v in g.items() if k.startswith('市|') or len(v) >= 8}
    city_m = {k.split('|')[1]: round(statistics.median(v), 2) for k, v in g.items() if k.startswith('市|')}
    MED[city] = {'dist': dist_m, 'city': city_m}
    print(city, 'med city:', city_m, {k: len(v) for k, v in list(g.items())[:3]})
json.dump(MED, open(f'{B}/medians_cy.json', 'w'), ensure_ascii=False)

def pre_med(city, dist):
    vals = [MED.get(city, {}).get('dist', {}).get(f'{dist}|{t}') or MED.get(city, {}).get('city', {}).get(t)
            or other_city_med(t)
            for t in ('電梯大樓', '華廈', '透天厝')]
    vals = [v for v in vals if v]
    return sorted(vals)[len(vals) // 2] if vals else 15.0

def other_city_med(t):
    chain = [t] + (['華廈'] if t == '電梯大樓' else [])
    for tt in chain:
        for c2 in ('嘉義市', '嘉義縣'):
            v = MED.get(c2, {}).get('city', {}).get(tt)
            if v: return v
    return None

def med_of(city, dist, t):
    chain = [t] + (['華廈'] if t == '電梯大樓' else [])
    for tt in chain:
        v = (MED.get(city, {}).get('dist', {}).get(f'{dist}|{tt}')
             or MED.get(city, {}).get('city', {}).get(tt))
        if v: return v
    return other_city_med(t) or 15.0

def unit_of(r):
    s = str(r.get('show_unitprice') or '')
    nums = re.findall(r'[\d.]+', s)
    if len(nums) >= 2: return (float(nums[0]) + float(nums[1])) / 2
    if len(nums) == 1 and float(nums[0]) > 0: return float(nums[0])
    try: return float(str(r.get('unitprice')).replace(',', '')) or None
    except Exception: return None

rows = []
for city in ['嘉義市', '嘉義縣']:
    seen = set()
    for ln in open(f'{B}/scan/{city}.jsonl', encoding='utf-8'):
        r = json.loads(ln)
        if str(r.get('type')) != '2' or r.get('is_newhouse'): continue
        p = r.get('price') or 0
        if not (100 <= p <= 2000): continue
        u = unit_of(r)
        if not u or u < 5 or u > 150: continue
        hid = str(r['houseid'])
        if hid in seen: continue
        seen.add(hid)
        rows.append({'city': city, 'id': hid, 'district': r['section_name'], 'street': r.get('street_name') or '',
                     'name': r.get('title') or '', 'price': p, 'ping': round((r.get('area') or 0) / 3.3057855, 2),
                     'unit': u, 'lay': r.get('room') or '',
                     'url': f'https://sale.591.com.tw/home/house/detail/2/{hid}.html',
                     'pre_ratio': round(u / pre_med(city, r['section_name']), 3)})
print('rows', len(rows), '嘉義市', sum(1 for x in rows if x['city'] == '嘉義市'))

CF = f'{B}/detail_cy.json'
det = json.load(open(CF)) if os.path.exists(CF) else {}
CC = f'{B}/coords_cy.json'
hc = json.load(open(CC)) if os.path.exists(CC) else {}
n_ok = n_miss = 0
for x in rows:
    k = x['id']
    if k not in det:
        try:
            j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail', params={'id': k}, headers=H, timeout=25).json()
            w = j.get('ware') or {}; loc = j.get('location') or {}; inf = j.get('info') or {}
            g = lambda sec, key: ((inf.get(sec) or {}).get(key) or {}).get('value')
            det[k] = {'shape': g('3', 'Shape'), 'kind': g('3', 'Kind'), 'addr': g('2', 'zAddress') or '',
                      'floor': g('2', 'Floor') or '', 'age': g('1', 'HouseAge') or '', 'layout': g('1', 'Layout') or '',
                      'community': re.sub(r'<[^>]+>', '', g('2', 'Community') or ''),
                      'lat': float(loc['lat']) if loc.get('lat') and 23 < float(loc['lat']) < 24 else None,
                      'lng': float(loc['lng']) if loc.get('lng') and 119.8 < float(loc['lng']) < 121 else None,
                      'ok': True}
        except Exception:
            det[k] = {'ok': False}
        time.sleep(0.3)
    v = det[k]
    if v.get('ok'): n_ok += 1
    else: n_miss += 1
json.dump(det, open(CF, 'w'))
print('detail ok', n_ok, 'miss', n_miss)

fine = []
for x in rows:
    v = det.get(x['id']) or {}
    if not v.get('ok'): continue
    t = (v.get('shape') or '').strip()
    t = {'住宅大樓': '電梯大樓', '華廈(10層含以下有電梯)': '華廈'}.get(t, t)
    if t not in TYPES | {'公寓', '別墅', '洋房'}: continue
    m = med_of(x['city'], x['district'], t)
    x2 = dict(x); x2.update({'typ': t, 'kind': v.get('kind') or '', 'addr': v.get('addr') or x['street'],
                             'floor': v.get('floor') or '', 'age': v.get('age') or '',
                             'community': v.get('community') or x['name'],
                             'ratio': round(x['unit'] / m, 3), 'med': m})
    la, lo = v.get('lat'), v.get('lng')
    if not la and hc.get(x['id']): la, lo = hc[x['id']]
    x2['latlng'] = [la, lo] if la and lo else None
    x2['in_range'] = bool(la and lo and _hav((la, lo), _AP7C) <= 3.0)
    fine.append(x2)
fine.sort(key=lambda x: x['ratio'])
print('fine', len(fine), 'in_range', sum(1 for x in fine if x['in_range']),
      Counter := __import__('collections').Counter(x['city'] for x in fine if x['in_range']))

def dupkeys(x):
    d = x['district']
    ks = set()
    if x.get('community'): ks.add((d, 'C', x['community']))
    if x.get('addr'): ks.add((d, 'A', x['addr']))
    return ks

ded = set(); prof = []
for x in fine:
    if x['typ'] not in TYPES: continue
    ks = dupkeys(x)
    if ks & ded: continue
    ded |= ks; prof.append(x)
    if len(prof) >= 30: break
pded = set()
for x in prof: pded |= dupkeys(x)
inr = []
for x in fine:
    if len(inr) >= 10: break
    if not x['in_range'] or x['typ'] not in TYPES: continue
    ks = dupkeys(x)
    if ks & pded: continue
    pded |= ks; inr.append(x)
json.dump({'profit': prof, 'inrange': inr, 'fine_n': len(fine)}, open(f'{B}/targets_cy.json', 'w'), ensure_ascii=False, indent=1)
print('SELECT DONE profit', len(prof), 'ratio', prof[0]['ratio'], '~', prof[-1]['ratio'], 'inrange', len(inr))
