# 任務3A 選取 v3：列表中古屋 → BFF detail → 門牌級坐標(官方門牌資料庫) → 獲利30 + 台積電近距10
import json, os, re, math, time, requests
from doorlib import DoorDB
D = os.path.expanduser
B = D('~/Task3/data/tsmc5')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0) Chrome/129', 'Referer': 'https://sale.591.com.tw/', 'Accept': 'application/json'}
# 台積電廠區錨點：OSM 廠區多邊形質心，經門牌資料庫登記地交叉驗證
# （14廠＝南科北路1號登記地 23.1083/120.2682，Δ0.5km；22廠在高雄楠梓園區，非台南）
_fab = json.load(open(f'{B}/fab_anchors.json'))
ANCH = {'台南市': {'14廠': (_fab['14廠']['lat'], _fab['14廠']['lon']),
                   '18廠': (_fab['18廠']['lat'], _fab['18廠']['lon'])},
        '高雄市': {'22廠': (_fab['22廠']['lat'], _fab['22廠']['lon'])}}
GEOC = DoorDB()

def target_coord(city, district, addr, pin):
    """官方門牌級優先 → 591 pin（經巷弄質心互校，>1km 視為插錯改信官方）→ 巷弄/道路質心"""
    r = None
    if addr:
        full = addr if addr.startswith(city) else f'{city}{district}{addr}'
        r = GEOC.geo(full)
    if r and r[2] == '門牌': return [round(r[0], 6), round(r[1], 6), '門牌']
    if pin and pin[0]:
        if r:
            if km(r[:2], pin) > 1.0:
                return [round(r[0], 6), round(r[1], 6), ('巷弄' if r[2] == '巷弄' else '道路') + '質心(揪錯pin)']
            return [pin[0], pin[1], '591定位']
        return [pin[0], pin[1], '591定位']
    if r: return [round(r[0], 6), round(r[1], 6), '巷弄質心' if r[2] == '巷弄' else '道路質心']
    return None
TSMC_DIST = {'台南市': {'善化區','新市區','安定區','歸仁區','新化區','關廟區','山上區','永康區','安南區','東區','中西區','北區','南區','安平區'},
             '高雄市': {'楠梓區','左營區','小港區','岡山區','仁武區','大社區','路竹區','橋頭區','彌陀區','鳥松區','三民區','鼓山區','左營區'}}
MED = json.load(open(f'{B}/medians.json'))
CF = f'{B}/detail3a.json'
det = json.load(open(CF)) if os.path.exists(CF) else {}
TYPES = {'電梯大樓', '華廈', '透天厝'}

def km(a, b): return round(math.hypot((a[0]-b[0])*111.19, (a[1]-b[1])*102.0), 2)

def unit_of(r):
    s = str(r.get('show_unitprice') or '')
    nums = re.findall(r'[\d.]+', s)
    if len(nums) >= 2: return (float(nums[0])+float(nums[1]))/2
    if len(nums) == 1 and float(nums[0]) > 0: return float(nums[0])
    try: return float(str(r.get('unitprice')).replace(',','')) or None
    except Exception: return None

def pre_med(city, dist):
    vals = [MED[city]['dist'].get(f'{dist}|{t}') or MED[city]['city'][t] for t in ('電梯大樓','華廈','透天厝')]
    return statistics_median(vals)

def statistics_median(v): return sorted(v)[len(v)//2]

def fetch_detail(hid):
    k = str(hid)
    if k in det: return det[k]
    try:
        j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail', params={'id': hid}, headers=H, timeout=25).json()
        w = j.get('ware') or {}; loc = j.get('location') or {}; inf = j.get('info') or {}
        g = lambda sec, key: ((inf.get(sec) or {}).get(key) or {}).get('value')
        v = {'shape': g('3','Shape'), 'kind': g('3','Kind'), 'addr': g('2','zAddress') or '',
             'floor': g('2','Floor') or '', 'age': g('1','HouseAge') or '', 'layout': g('1','Layout') or '',
             'community': re.sub(r'<[^>]+>', '', g('2','Community') or ''),
             'lat': float(loc['lat']) if loc.get('lat') and 21 < float(loc['lat']) < 26 else None,
             'lng': float(loc['lng']) if loc.get('lng') and 119 < float(loc['lng']) < 123 else None,
             'ok': True}
    except Exception:
        v = {'ok': False}
    det[k] = v
    return v

rows = []
for city in ['台南市', '高雄市']:
    seen = set()
    for ln in open(f'{B}/scan3A/{city}.jsonl'):
        r = json.loads(ln)
        if str(r.get('type')) != '2' or r.get('is_newhouse'): continue
        p = r.get('price') or 0
        if not (100 <= p <= 2000): continue
        u = unit_of(r)
        if not u or u < 5 or u > 150: continue
        hid = str(r['houseid'])
        if hid in seen: continue
        seen.add(hid)
        d = r['section_name']
        rows.append({'city': city, 'id': hid, 'district': d, 'street': r.get('street_name') or '',
                     'name': r.get('title') or '', 'price': p, 'ping': round((r.get('area') or 0)/3.3057855, 2),
                     'unit': u, 'lay': r.get('room') or '',
                     'url': f'https://sale.591.com.tw/home/house/detail/2/{hid}.html',
                     'pre_ratio': round(u/pre_med(city, d), 3)})
    print(city, 'resale', sum(1 for x in rows if x['city']==city), flush=True)

# ── 信義房屋雙源掃描（Ed 11-19 規則：除 591 外必掃信義）增量件進同一 geo/比率機制 ──
import sys as _sys
_sys.path.insert(0, D('~/Task3/scripts/sinyi'))
from sinyi_load import load as _sy_load
SY_MAP = {'透天': '透天厝', '華廈': '華廈', '大樓': '電梯大樓', '公寓': '公寓', '別墅': '別墅', '產品增建': '透天厝'}
for city in ['台南市', '高雄市']:
    _pool591 = [json.loads(l) for l in open(f'{B}/scan3A/{city}.jsonl')]
    _n0 = sum(1 for x in rows if x['city'] == city)
    for r in _sy_load(city, 'sale', pool591_rows=_pool591):
        t = SY_MAP.get(r.get('build_purpose') or '')
        p = r.get('price') or 0
        ping = r.get('area')
        d = r.get('section_name') or ''
        if not t or not ping or not d or not (100 <= p <= 2000):
            continue
        u = round(p / ping, 2)
        if not (5 <= u <= 150):
            continue
        hid = 'SY-' + r['code']
        rows.append({'city': city, 'id': hid, 'district': d, 'street': (r.get('address') or '')[len(city) + len(d):],
                     'name': r.get('title') or '', 'price': p, 'ping': round(ping, 2), 'unit': u, 'lay': '',
                     'url': r['url'], 'sinyi': True,
                     'pre_ratio': round(u / pre_med(city, d), 3)})
        det.setdefault(hid, {'ok': True, 'shape': t, 'kind': '', 'addr': r.get('address') or '',
                             'floor': '', 'age': (f"{r['houseage']}年" if r.get('houseage') else ''),
                             'layout': '', 'community': (r.get('title') or '').strip(),
                             'lat': None, 'lng': None})
    print(city, 'sinyi +', sum(1 for x in rows if x['city'] == city) - _n0, flush=True)

out = {}
n_ok = 0
for city in ['台南市', '高雄市']:
    R = [x for x in rows if x['city'] == city]
    fetch = sorted(R, key=lambda x: x['pre_ratio'])[:95]
    extra = [x for x in R if x['district'] in TSMC_DIST[city] and x not in fetch]
    for x in fetch + extra:
        if str(x['id']).startswith('SY-'):
            continue  # 信義物件已有合成 det，不打 591 detail API
        cached = str(x['id']) in det
        v = fetch_detail(x['id'])
        if v.get('ok'): n_ok += 1
        if not cached: time.sleep(0.35)
    fine = []
    for x in R:
        v = det.get(x['id']) or {}
        if not v.get('ok'): continue
        t = (v.get('shape') or '').strip()
        t = {'住宅大樓': '電梯大樓', '華廈(10層含以下有電梯)': '華廈'}.get(t, t)
        if t not in TYPES | {'公寓', '別墅', '洋房'}: continue
        m = MED[city]['dist'].get(f"{x['district']}|{t}") or MED[city]['city'].get(t) or MED[city]['city']['電梯大樓']
        x2 = dict(x); x2.update({'typ': t, 'kind': v.get('kind') or '', 'addr': v.get('addr') or x['street'],
                                 'floor': v.get('floor') or '', 'age': v.get('age') or '',
                                 'community': v.get('community') or x['name'],
                                 'ratio': round(x['unit']/m, 3), 'med': m})
        if x.get('sinyi'):
            x2['sinyi'] = True
        tc = target_coord(city, x['district'], x2['addr'], (v.get('lat'), v.get('lng')))
        if tc:
            x2['latlng'] = tc[:2]; x2['geo_src'] = tc[2]
            ds = {k: km(tc[:2], a) for k, a in ANCH[city].items()}
            x2['km'] = min(ds.values()); x2['km_at'] = min(ds, key=ds.get)
        else:
            x2['latlng'] = None; x2['geo_src'] = '無法定位'; x2['km'] = None
        fine.append(x2)
    fine.sort(key=lambda x: x['ratio'])
    ded = set(); prof = []
    for x in fine:
        if x['typ'] not in TYPES: continue
        k2 = (x['district'], x['community'] or x['addr'])
        if k2 in ded: continue
        ded.add(k2); prof.append(x)
        if len(prof) >= 30: break
    pids = {x['id'] for x in prof}
    def _key(x): return (x['district'], x['community'] or x['addr'])
    pded = {_key(x) for x in prof}
    near, nded = [], set(pded)
    def take(pool, note=None):
        for x in pool:
            if len(near) >= 10: return
            if _key(x) in nded: continue
            nded.add(_key(x))
            if note: x = dict(x); x['km_note'] = note
            near.append(x)
    take(sorted([x for x in fine if x.get('km') is not None and x['km'] <= 5
                 and x['district'] in TSMC_DIST[city]], key=lambda x: (x['typ'] not in TYPES, x['ratio'])))
    for lim in (6, 8, 12):
        if len(near) >= 10: break
        take(sorted([x for x in fine if x.get('km') is not None and 5 < x['km'] <= lim
                     and x['district'] in TSMC_DIST[city]], key=lambda x: (x['typ'] not in TYPES, x['ratio'])), f'{lim}公里放寬')
    near = near[:10]
    out[city] = {'profit30': prof, 'tsmc10': near, 'fine_n': len(fine)}
    print(city, 'fine', len(fine), 'profit ratio', prof[0]['ratio'], '~', prof[-1]['ratio'], 'tsmc', len(near), flush=True)
    json.dump(out, open(f'{B}/targets3a.json', 'w'), ensure_ascii=False, indent=1)
json.dump(det, open(CF, 'w'))
print('SELECT DONE ok=', n_ok)
