# 任務3A B組重選 v3b：限定「fab_bounds.json 各廠中心為圓心、半徑3km 圓」內（Ed 11-03 修訂，取代四角界定域）
# A組 profit30 原封不動沿用 targets3a.json 現值；只重挑 tsmc10。
import json, os, re, math, shutil
from doorlib import DoorDB
D = os.path.expanduser
B = D('~/.hermes/cache/scratch/tsmc5')
_fab = json.load(open(f'{B}/fab_anchors.json'))
FABS = {'台南市': [('14廠', _fab['14廠']['lat'], _fab['14廠']['lon']),
                   ('18廠', _fab['18廠']['lat'], _fab['18廠']['lon']),
                   ('6廠', 23.110165, 120.272290)],
        '高雄市': [('22廠', _fab['22廠']['lat'], _fab['22廠']['lon'])]}
# 界定域：四角端點构成的矩形（lat/lon 邊界）
BOXES = json.load(open(f'{D("~/共同任務A/fab_bounds.json")}'))
def fab_centers(city):
    # 台積電近距定義（Ed 11-03 修訂）：廠區中心為圓心、半徑 3km 圓
    return [(f['fab'].split('（')[0], f['lat'], f['lon']) for f in BOXES[city]]
GEOC = DoorDB()
MED = json.load(open(f'{B}/medians.json'))
det = json.load(open(f'{B}/detail3a.json'))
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
    return sorted(vals)[len(vals)//2]
def target_coord(city, district, addr, pin):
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
TG = f'{B}/targets3a.json'
shutil.copy(TG, f'{B}/targets3a.v3bak.json')
OUT = json.load(open(TG))
for city in ['台南市', '高雄市']:
    bb = fab_centers(city)
    fine = []
    for ln in open(f'{B}/scan3A/{city}.jsonl'):
        r = json.loads(ln)
        if str(r.get('type')) != '2' or r.get('is_newhouse'): continue
        p = r.get('price') or 0
        if not (100 <= p <= 2000): continue
        u = unit_of(r)
        if not u or u < 5 or u > 150: continue
        hid = str(r['houseid'])
        v = det.get(hid) or {}
        if not v.get('ok'): continue
        t = (v.get('shape') or '').strip()
        t = {'住宅大樓': '電梯大樓', '華廈(10層含以下有電梯)': '華廈'}.get(t, t)
        if t not in TYPES | {'公寓', '別墅', '洋房'}: continue  # 同原 fine 範圍
        d = r['section_name']
        m = MED[city]['dist'].get(f'{d}|{t}') or MED[city]['city'].get(t) or MED[city]['city']['電梯大樓']
        x = {'city': city, 'id': hid, 'district': d, 'street': r.get('street_name') or '',
             'name': r.get('title') or '', 'price': p, 'ping': round((r.get('area') or 0)/3.3057855, 2),
             'unit': u, 'lay': r.get('room') or '',
             'url': f'https://sale.591.com.tw/home/house/detail/2/{hid}.html',
             'pre_ratio': round(u/pre_med(city, d), 3),
             'typ': t, 'kind': v.get('kind') or '', 'addr': v.get('addr') or '',
             'floor': v.get('floor') or '', 'age': v.get('age') or '',
             'community': v.get('community') or '', 'ratio': round(u/m, 3), 'med': m}
        tc = target_coord(city, d, x['addr'], (v.get('lat'), v.get('lng')))
        if tc: x['latlng'] = tc[:2]; x['geo_src'] = tc[2]
        else: x['latlng'] = None; x['geo_src'] = '無法定位'
        fine.append(x)
    prof = OUT[city]['profit30']
    def _key(x): return (x['district'], x['community'] or x['addr'])
    nded = {_key(x) for x in prof}
    cands = []
    for x in fine:
        if not x['latlng'] or _key(x) in nded: continue
        la, lo = x['latlng']
        for fab, flat, flon in bb:
            kv = km(x['latlng'], (flat, flon))
            if kv <= 3.0:
                x2 = dict(x)
                x2['km'] = kv; x2['km_at'] = fab
                x2['km_note'] = '廠區中心3km圓內'
                nded.add(_key(x))
                cands.append(x2)
                break
    cands.sort(key=lambda x: (x['typ'] not in TYPES, x['ratio']))  # 同原規則：三型優先，再依比率
    near = cands[:10]
    OUT[city]['tsmc10'] = near
    OUT[city]['box_n'] = len(cands)
    print(city, 'pool fine', len(fine), '圓內候選', len(cands), '取', len(near))
    for x in near:
        print(f"  {x['name'][:16]:<16}｜{x['district']:<4}｜{x['typ']}｜{x['km_at']} {x['km']}km｜比率{x['ratio']}")
    json.dump(OUT, open(TG, 'w'), ensure_ascii=False, indent=1)
print('SELECT3B DONE')
