# 5A redo 1120 — S3：組裝終章（A/B章=續存keep＋新掛、下架附錄含另掛線索、信義台北附錄⑧）→ redo1120_final.json + map5a3_1120.json
import json, os, re
B = os.path.expanduser('~/Task5/data/t5a')
s1 = json.load(open(f'{B}/t5a3_redo1120_s1.json'))
pool = {}
for ln in open(f'{B}/台北市_1120.jsonl', encoding='utf-8'):
    try:
        r = json.loads(ln)
        if r.get('houseid'): pool[str(r['houseid'])] = r
    except Exception: pass
p13 = {}
for ln in open(f'{B}/台北市_1113.jsonl', encoding='utf-8'):
    try:
        r = json.loads(ln)
        if r.get('houseid'): p13[str(r['houseid'])] = r
    except Exception: pass
pub, goneflag, nospec = {}, set(), set()
for ln in open(f'{B}/pubfac_dom.jsonl', encoding='utf-8'):
    r_ = json.loads(ln); i = str(r_['id'])
    if r_.get('pub') is not None and not r_.get('gone') and not r_.get('nospec'): pub[i] = r_['pub']
    elif r_.get('gone'): goneflag.add(i)
    elif r_.get('nospec'): nospec.add(i)
pins = {}
if os.path.exists(f'{B}/newpins.jsonl'):
    for ln in open(f'{B}/newpins.jsonl', encoding='utf-8'):
        r_ = json.loads(ln)
        if r_.get('lat'): pins[str(r_['id'])] = (r_['lat'], r_['lng'])
main = {str(x['id']): x for x in json.load(open(f'{B}/main.json'))}
se4 = {str(x['id']): x for x in json.load(open(f'{B}/sel5.json'))}
rents = json.load(open(f'{B}/rents_live.json'))
def base(i, chap, new=False):
    r = pool.get(str(i)) or p13.get(str(i)) or {}
    m = main.get(str(i)) or se4.get(str(i)) or {}
    qz = (m.get('qz') or r.get('area') or 0)
    up = float(r.get('unitprice') or m.get('unit') or 0)
    upy = up*10000 if 0 < up < 3000 else up
    pin = pins.get(str(i)) or m.get('latlng') or r.get('latlng')
    out = {'id': str(i), 'chap': chap, 'new': new,
           'sec': r.get('section_name') or m.get('sec') or m.get('section_name') or '',
           'addr': (r.get('address') or m.get('addr') or '').replace('台北市', ''),
           'floor': r.get('floor') or m.get('floor') or '',
           'shape': r.get('shape_name') or '',
           'room': r.get('room') or '',
           'age': r.get('building_age') or '',
           'price': r.get('price') or m.get('total') or 0,
           'qz': qz, 'unit': upy,
           'title': (r.get('title') or m.get('title') or '').strip(),
           'url': f"https://sale.591.com.tw/home/house/detail/2/{i}.html",
           'latlng': list(pin) if pin else None,
           'rent': (rents.get(str(i)) or {}).get('med')}
    if str(i) in pub and qz: out['pub'] = round(pub[str(i)]/qz*100, 1)
    if str(i) in nospec: out['nospec'] = True
    return out
A = [base(i, 'A') for i in s1['A_keep']] + [base(i, 'A', True) for i in s1['A_new']]
Bn = [base(i, 'B') for i in s1['B_keep']] + [base(i, 'B', True) for i in s1['B_new']]
# 7日內已下架（S2 覆核）剔除
A = [x for x in A if x['id'] not in goneflag]
Bn = [x for x in Bn if x['id'] not in goneflag]
n_gone_new = len(s1['A_new']) + len(s1['B_new']) - len([1 for i in s1['A_new'] if i not in goneflag]) - len([1 for i in s1['B_new'] if i not in goneflag])
# B_new 若補到公設比>20% → 移出主章到剔除清單
B_ok, B_cut = [], []
for x in Bn:
    if x.get('pub') is not None and x['pub'] > 20.1: B_cut.append(x)
    elif x.get('new') and x.get('nospec'): B_cut.append({**x, 'cut': '無公設資料'})
    elif x.get('new') and x.get('pub') is None: B_cut.append({**x, 'cut': '待補公設比'})
    else: B_ok.append(x)
gone = []
for i in s1['A_gone'] + s1['B_gone']:
    m = main.get(str(i)) or se4.get(str(i)) or {}
    r13 = p13.get(str(i)) or {}
    gone.append({'id': str(i),
                 'sec': (m.get('sec') or r13.get('section_name') or ''),
                 'addr': (m.get('addr') or r13.get('address') or '').replace('台北市', ''),
                 'chap': 'A' if str(i) in [str(k) for k in s1['A_keep']+s1['A_gone']] else 'B',
                 'relist': s1['relist'].get(str(i), [])})
# 破線剔除（漲破115万）
over = [base(i, 'O') for i in s1['A_over'] + s1['B_over']]
# 信義台北附錄⑧：六區、≤115萬/坪(信義無unit須自算：總價萬/建坪)、公寓無電梯1-3樓 或 電梯型
def sy_ok(r):
    try:
        pr = float(str(r.get('price')).replace(',', ''))
        pg = float(str(r.get('ping') or r.get('area') or 0))
    except Exception: return False
    if not (0 < pr <= 3000 and 0 < pg): return False
    return pr/pg*10000 <= 1_150_000
SY = []
syf = f'{B}/../../Task3/data/sinyi/台北市_sale.jsonl'
syf = os.path.expanduser('~/Task3/data/sinyi/台北市_sale.jsonl')
if os.path.exists(syf):
    ZH = {'中山區','松山區','大安區','中正區','信義區','大同區'}
    VICE = re.compile(r'(店面|店辦|店住|商辦|辦公|工業|倉庫|車位|增建|違建|頂加|套房|雅房|出租中|包租|月收|收租)')
    for ln in open(syf, encoding='utf-8'):
        r = json.loads(ln)
        if (r.get('section_name') or '') not in ZH: continue
        if not sy_ok(r): continue
        t = str(r.get('title') or '')
        if VICE.search(t + str(r.get('address') or '')): continue
        SY.append({'id': str(r.get('code')), 'sec': r.get('section_name'), 'addr': str(r.get('address') or ''),
                   'price': r.get('price'), 'ping': r.get('area'), 'title': t[:40],
                   'url': r.get('url'), 'latlng': None, 'kind': r.get('build_purpose') or ''})
final = {'A': A, 'B': B_ok, 'B_cut': B_cut, 'gone': gone, 'over': over, 'SY': SY,
         'stat': {'A_keep': len(s1['A_keep']), 'A_new': len(s1['A_new']), 'B_keep': len(s1['B_keep']),
                  'B_new_ok': len([x for x in B_ok if x.get('new')]), 'B_cut': len(B_cut),
                  'gone': len(gone), 'over': len(over), 'SY': len(SY), 'new_gone7d': n_gone_new}}
json.dump(final, open(f'{B}/redo1120_final.json', 'w'), ensure_ascii=False, indent=0)
import csv as _csv, math as _m
MRT = [(r['name'], float(r['latitude']), float(r['longitude'])) for r in
       _csv.DictReader(open(os.path.expanduser('~/CommonTasks/mrt/mrt_stations.csv'), encoding='utf-8-sig')) if r.get('latitude')]
def nm(lat, lng):
    if not lat: return '', ''
    n, dd = '', 9e18
    for name, la, lo in MRT:
        d = ((la-lat)*111000)**2 + ((lo-lng)*101500)**2
        if d < dd: dd, n = d, name
    return n, int(round(dd**0.5))
maprows = []
for x in A + B_ok:
    if not x.get('latlng'): continue
    mr, mm_ = nm(x['latlng'][0], x['latlng'][1])
    maprows.append({'id': x['id'], 'grp': x['chap'], 't': x['title'][:30], 'addr': x['sec'] + ' ' + x['addr'],
                    'price': x['price'], 'unit': x['unit'], 'qz': x['qz'], 'floor': x['floor'], 'age': str(x['age']),
                    'ratio': None, 'pub': x.get('pub'), 'mrt': mr, 'mrt_m': mm_, 'dead': False,
                    'new': bool(x.get('new')), 'ns': bool(x.get('nospec')),
                    'lat': x['latlng'][0], 'lng': x['latlng'][1], 'url': x['url']})
json.dump(maprows, open(f'{B}/map5a3_1120.json', 'w'), ensure_ascii=False)
print('A', len(A), 'B', len(B_ok), 'B剔除', len(B_cut), '下架', len(gone), '破線', len(over), '信義⑧', len(SY), 'map', len(maprows))
