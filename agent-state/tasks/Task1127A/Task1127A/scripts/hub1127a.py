# hub1127a：housedb → 1127A 報告鏈輸入檔（資料層切換 12-08）
# 只重寫 591 來源的池檔（sale_591/det_591/sale_shape/rent_591*/rent_pins/rent_floor/park_591*）；
# 永慶/PTT/ohmi/信義/LVR 檔不動。下架偵測改用 housedb 生命週期（is_active/gone_at）。
import json, os, re, sqlite3, sys

sys.path.insert(0, os.path.expanduser('~/Task1127A/scripts'))
from t1127lib import D, R, DISTRICTS, dist, park_class

DB = '/mnt/d/h-data/housedb/houses.db'
YEAR = int(__import__('datetime').date.today().year)

conn = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
conn.row_factory = sqlite3.Row

# ── 舊層地址繼承（舊檔有巷級地址，housedb 只到路段級）──
def ld(f, default=None):
    try:
        return json.load(open(D + f, encoding='utf-8'))
    except Exception:
        return default if default is not None else []

old_sale_addr = {str(r.get('id')): str(r.get('地址') or '') for r in ld('sale_591.json')}
old_rent_addr = {str(r.get('id')): str(r.get('地址') or '') for r in ld('rent_591.json')}
old_park_addr = {}
for f in ('park_591.json', 'park_591_rent.json'):
    for r in ld(f):
        old_park_addr[str(r.get('id'))] = str(r.get('地址') or '')
# 12-09：housedb 車位多為市中心 fallback 座標，OSM 巷級定位成功率過低（3/87）。
# 舊車位池（v8 管線）已帶人工校過座標，優先繼承；舊池沒的才用 housedb 原值。
_FB = (25.0564617, 121.5281307)
old_park_geo = {}
_BKD = os.path.expanduser('~/Task1127A/data_bak_pre_hub_1208/')
for f in ('park_591.json', 'park_591_rent.json'):
    rows = []
    for base in (_BKD, D):
        try:
            rows += json.load(open(base + f, encoding='utf-8'))
        except Exception:
            pass
    for r in rows:
        la, ln = r.get('lat'), r.get('lng')
        if la and ln and (round(float(la), 7), round(float(ln), 7)) != _FB:
            old_park_geo[str(r.get('id'))] = (float(la), float(ln))
old_det_addr = {}
try:
    for ln in open(D + 'det_591.jsonl', encoding='utf-8'):
        d = json.loads(ln)
        if d.get('addr'):
            old_det_addr[str(d.get('id'))] = str(d['addr'])
except FileNotFoundError:
    pass

# ── 主要刊登＋標的＋最新快照 ──
rows = conn.execute("""
    SELECT l.id lid, l.source_id sid, l.listing_type, l.kind, l.title, l.url,
           l.is_active, l.attrs, p.district, p.road, p.lat, p.lng, p.floor AS pfloor,
           p.built_year, p.building_ping, s.price, s.extra,
           (SELECT path FROM raw_page WHERE listing_id = l.id ORDER BY id DESC LIMIT 1) rpath
    FROM listing l JOIN property p ON p.id = l.property_id
    LEFT JOIN listing_snapshot s
           ON s.id = (SELECT id FROM listing_snapshot
                      WHERE listing_id = l.id ORDER BY id DESC LIMIT 1)
    WHERE l.duplicated = 0 AND p.duplicated = 0
""").fetchall()

def A(r):
    try:
        return json.loads(r['attrs'] or '{}')
    except Exception:
        return {}

def E(r):
    try:
        return json.loads(r['extra'] or '{}')
    except Exception:
        return {}

# rent_kind 回退：union parser 之前抓的租盤 extra 無 rent_kind → 本地讀快照文字重套 hero 徽章邏輯
import gzip
_RK = re.compile(r'(獨立套房|分租套房|整層住家|雅房)')
_LEAD = re.compile(r'(?<![0-9A-Za-z])[RQ]\d{7,9}')
def rent_kind_from_text(r):
    if not r['rpath']:
        return ''
    p = os.path.join('/mnt/d/h-data/housedb', r['rpath'])
    try:
        opener = gzip.open if p.endswith('.gz') else open
        with opener(p, 'rt', encoding='utf-8', errors='ignore') as fh:
            text = json.load(fh).get('text', '')
    except Exception:
        return ''
    m = _LEAD.search(text)
    seg = text[m.end():m.end() + 1200] if m else ''
    m2 = _RK.search(seg)
    return m2.group(1) if m2 else ''

def num(v):
    try:
        f = float(v)
        return f if f > 0 else None
    except (TypeError, ValueError):
        return None

def addr_of(r, old):
    base = (r['district'] or '') + (r['road'] or '')
    o = old.get(str(r['sid']), '')
    return o if len(o) > len(base) else base

def floor_str(r):
    a = A(r)
    f, tf = str(a.get('floor') or r['pfloor'] or ''), str(a.get('total_floors') or '')
    if '/' in f:
        return f
    if f and tf and f.isdigit():
        return f'{f}F/{tf}F'
    return (f'{f}F' if f.isdigit() else f)

sale591, det, shape, rent591, nopin, pins, rfloors = [], [], [], [], [], [], []
nop_src = []
park_sale, park_rent = [], []
gone_ids = {str(r['sid']) for r in rows if not r['is_active']}
live_ids = {str(r['sid']) for r in rows if r['is_active']}

for r in rows:
    if not r['is_active']:
        continue
    a, e = A(r), E(r)
    sec = r['district'] or ''
    if sec not in DISTRICTS:
        continue
    lat, lng = num(r['lat']), num(r['lng'])
    d = dist(lat, lng) if (lat and lng) else None
    sid = str(r['sid'])

    if r['listing_type'] == 'sale' and r['kind'] == '住宅':
        price = num(r['price'])
        if not price or not d or d > R:
            continue
        qz = num(r['building_ping'])
        age = str(YEAR - int(r['built_year'])) if num(r['built_year']) else ''
        addr = addr_of(r, old_sale_addr)
        url = f'https://sale.591.com.tw/home/house/detail/2/{sid}.html'
        sale591.append({'id': sid, '來源': '591', '地址': addr, '距離m': int(d),
                        '總價萬': round(price / 1e4), '列表坪': qz,
                        '列表單價': round(price / 1e4 / qz, 2) if qz else '',
                        '權狀坪': qz, '樓層': floor_str(r), '屋齡': age,
                        '標題': r['title'] or '', 'url': url})
        det.append({'id': sid, 'addr': addr or addr_of(r, old_det_addr) or r['road'] or 'x',
                    'lat': lat, 'lng': lng, 'floor': floor_str(r), 'age': age,
                    'qz': qz, 'state': '0', 'qztry': 1})
        m = re.search(r'([2-9])\s*套房', r['title'] or '')
        shape.append({'id': sid, 'room': a.get('rooms') or '', 'hall': a.get('halls') or '',
                      'toilet': a.get('baths') or '', 'suite_t': m.group(1) if m else ''})

    elif r['listing_type'] == 'rent' and r['kind'] != '車位':
        rent = num(r['price'])
        if not rent:
            continue
        ping = num(r['building_ping'])
        addr = addr_of(r, old_rent_addr)
        rk = e.get('rent_kind') or ''
        if not rk:
            rk = rent_kind_from_text(r)
        lay = ''.join(x for x in ((a.get('rooms') and f"{a['rooms']}房") or '',
                                  (a.get('halls') and f"{a['halls']}廳") or '') if x)
        fl = floor_str(r)
        url = r['url'] or f'https://rent.591.com.tw/{sid}'
        if d is None:
            nopin.append({'id': sid, '地址': addr, '月租': int(rent), '坪': ping,
                          '定位': '無pin', 'url': url})
            nop_src.append((r, addr, rk, lay, fl, rent, ping))
        elif d <= R:
            rent591.append({'id': sid, '來源': '591', '型態': rk, '月租': int(rent),
                            '坪': ping, '每坪': round(rent / ping) if ping else '',
                            '樓層': fl, '地址': addr, '格局': lay, '距離m': int(d), 'url': url})
            pins.append({'id': sid, 'sec': sec, 'kind': rk, 'rent_txt': str(int(rent)),
                         'ping': ping, 'addr_txt': addr, 'layout': lay, 'floor': fl,
                         'page': '', 'rent': int(rent),
                         'shape': a.get('building_type') or '', 'kind2': rk,
                         'addr': addr, 'lat': lat, 'lng': lng})
            if fl:
                rfloors.append({'id': sid, 'floor': fl, 'f2': '1'})

    elif r['listing_type'] == 'sale' and r['kind'] == '車位':
        if (round(lat or 0, 7), round(lng or 0, 7)) == _FB or not (lat and lng):
            og = old_park_geo.get(str(r['sid']))
            if og:
                lat, lng = og
                d = dist(lat, lng)
        price = num(r['price'])
        if not price or not d or d > R:
            continue
        ping = num(r['building_ping'])
        up = num(a.get('unit_price'))
        park_sale.append({'id': sid, '來源': '591', '標題': r['title'] or '',
                          '車型': e.get('park_type') or '', '坪': ping,
                          '總價萬': round(price / 1e4),
                          '單價': round(up / 1e4, 2) if up else (round(price / 1e4 / ping, 2) if ping else ''),
                          '地址': addr_of(r, old_park_addr),
                          'url': f'https://sale.591.com.tw/home/house/detail/2/{sid}.html',
                          '距離m': int(d), 'lat': lat, 'lng': lng})

    elif r['listing_type'] == 'rent' and r['kind'] == '車位':
        if (round(lat or 0, 7), round(lng or 0, 7)) == _FB or not (lat and lng):
            og = old_park_geo.get(str(r['sid']))
            if og:
                lat, lng = og
                d = dist(lat, lng)
        rent = num(r['price'])
        if not rent or not d or d > R:
            continue
        ping = num(r['building_ping'])
        pt = e.get('park_type') or ''
        park_rent.append({'id': sid, '來源': '591', '標題': r['title'] or '',
                          '形態標': pt, '分類': park_class((r['title'] or '') + ' ' + pt),
                          '坪': ping, '月租': int(rent),
                          '每坪': round(rent / ping) if ping else '',
                          '地址': addr_of(r, old_park_addr),
                          'url': r['url'] or f'https://rent.591.com.tw/{sid}',
                          '距離m': int(d), 'lat': lat, 'lng': lng})

# ── nopin 定位：門牌庫優先、OSM 補（依地址快取，OSM 網路上限 400 條）──
from t1127lib import geo_door, geo_osm
_geo_cache, _geo_net, _geo_ok = {}, 0, 0
for (r, addr, rk, lay, fl, rent, ping) in nop_src:
    if not addr:
        continue
    if addr in _geo_cache:
        g = _geo_cache[addr]
    else:
        full = addr if addr.startswith('台北') else '台北市' + addr
        try:
            g = geo_door(full)
        except Exception:
            g = None
        if not g and _geo_net < 400:
            _geo_net += 1
            try:
                g = geo_osm(full)
            except Exception:
                g = None
        _geo_cache[addr] = g
    if not g:
        continue
    dd = dist(g[0], g[1])
    if dd is None or dd > R:
        continue
    sid = str(r['sid'])
    nopin[:] = [x for x in nopin if x['id'] != sid]
    url = r['url'] or f'https://rent.591.com.tw/{sid}'
    rent591.append({'id': sid, '來源': '591', '型態': rk, '月租': int(rent),
                    '坪': ping, '每坪': round(rent / ping) if ping else '',
                    '樓層': fl, '地址': addr, '格局': lay, '距離m': int(dd), 'url': url})
    pins.append({'id': sid, 'sec': r['district'] or '', 'kind': rk, 'rent_txt': str(int(rent)),
                 'ping': ping, 'addr_txt': addr, 'layout': lay, 'floor': fl,
                 'page': '', 'rent': int(rent),
                 'shape': (A(r).get('building_type') or ''), 'kind2': rk,
                 'addr': addr, 'lat': g[0], 'lng': g[1]})
    if fl:
        rfloors.append({'id': sid, 'floor': fl, 'f2': '1'})
    _geo_ok += 1

# 已下架單列：舊池有、housedb 已 gone → det 列 addr 清空（report 剔除＋單列邏輯）
det_ids = {str(x['id']) for x in det}
for sid in old_sale_addr:
    if sid in gone_ids and sid not in det_ids:
        det.append({'id': sid, 'addr': '', 'lat': None, 'lng': None, 'floor': '',
                    'age': '', 'qz': '', 'state': '0', 'qztry': 1})

def wjson(obj, name):
    tmp = D + name + '.tmp'
    json.dump(obj, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False)
    os.replace(tmp, D + name)

def wjsonl(lines, name):
    tmp = D + name + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        for x in lines:
            fh.write(json.dumps(x, ensure_ascii=False) + '\n')
    os.replace(tmp, D + name)

wjson(sale591, 'sale_591.json'); wjsonl(det, 'det_591.jsonl')
wjsonl(shape, 'sale_shape.jsonl')
wjson(rent591, 'rent_591.json'); wjson(nopin, 'rent_591_nopin.json')
wjsonl(pins, 'rent_pins.jsonl'); wjsonl(rfloors, 'rent_floor.jsonl')
wjson(park_sale, 'park_591.json'); wjson(park_rent, 'park_591_rent.json')

print(f'HUB 售住宅 {len(sale591)}（舊1016）｜租套房 {len(rent591)}＋無pin {len(nopin)}（舊1123）'
      f'｜車位售 {len(park_sale)}（舊110）｜車位租 {len(park_rent)}（舊196）'
      f'｜下架單列 {sum(1 for x in det if not x["addr"])}｜nopin定位回池 {_geo_ok}')
