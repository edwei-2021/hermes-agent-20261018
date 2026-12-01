# 34 件法拍全量座標判定三區域（DoorDB doorlib 正典→Photon 備援節流 1.2s）
import json, re, sqlite3, sys, time, urllib.parse, requests
sys.path.insert(0, '/home/kevin/Task3/scripts/tsmc5')
from doorlib import tm2_to_wgs
B = '/home/kevin/Task5/data/t5a'
Z1 = [(25.066662, 121.517459), (25.066662, 121.568273), (25.031537, 121.568273), (25.031537, 121.514722)]
Z2 = [(25.031537, 121.519214), (25.031537, 121.537542), (25.025612, 121.537542), (25.025612, 121.519214)]
Z3 = [(25.02665466, 121.52205063), (25.02456935, 121.55288016), (25.01130116, 121.53719062)]
ZONES = [('第1區域', Z1), ('第2區域', Z2), ('第3區域', Z3)]

def in_poly(pt, poly):
    x, y = pt; ins = False; n = len(poly); j = n - 1
    for i in range(n):
        xi, yi = poly[i]; xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
            ins = not ins
        j = i
    return ins

db = sqlite3.connect('/mnt/d/h-data/geo/door.db')
cur = db.cursor()

def parse_addr(addr):
    m = re.match(r'(?:臺?台北市)(\S+?[區鄉])\s*(.+)', addr)
    if not m:
        return None, None
    town, rest = m.group(1), m.group(2)
    rest = re.sub(r'([一二三四五六七八九])段', lambda x: x.group(1)[0] + '', rest)
    rest = rest.replace('一段', '1段').replace('二段', '2段').replace('三段', '3段') \
               .replace('四段', '4段').replace('五段', '5段')
    return town, rest

def door_geo(addr):
    town, rest = parse_addr(addr)
    if not town:
        return None
    d = cur.execute("SELECT code FROM district WHERE name=? AND code LIKE '63%'", (town,)).fetchone()
    if not d:
        return None
    code = d[0]
    m = re.match(r'(\S+?(?:路|街|道|巷|弄)(?:\d+段)?)(?:(\d+)巷)?(?:(\d+)弄)?(?:之?(\d+)|-(\d+))?', rest)
    if not m:
        return None
    road, xiang, nong, h1, h2 = m.groups()
    hao = h1 or h2 or ''
    for try_hao in (hao, hao + '之' + (h2 or '')):
        r = cur.execute("SELECT e,n FROM door WHERE code=? AND road=? AND xiang=? AND hao LIKE ?",
                        (code, road, (xiang or '') + '巷' if xiang else '', try_hao)).fetchone()
        if r:
            lat, lng = tm2_to_wgs(r[0] / 1000.0, r[1] / 1000.0)
            return lat, lng, 'DoorDB'
    return None

def photon(addr):
    u = 'https://photon.komoot.io/api/?limit=1&' + urllib.parse.urlencode({'q': addr})
    try:
        j = requests.get(u, timeout=20, headers={'User-Agent': 'hermes-5a'}).json()
        f = j['features'][0]
        return f['geometry']['coordinates'][1], f['geometry']['coordinates'][0]
    except Exception:
        return None

raw = open(B + '/_auc_tp.json').read()
te_items = []
for ln in raw.splitlines():
    if ln.startswith('data:'):
        te_items = json.loads(json.loads(ln[5:])['result']['content'][0]['text'])['items']; break
d14 = json.load(open('/home/kevin/.hermes/data/auction_raw/台北市_house.json'))['items']
by_lot = {it['lot_key']: it for it in te_items}
for it in d14:
    if it['lot_key'] in by_lot and it.get('lat'):
        by_lot[it['lot_key']]['lat'] = it['lat']; by_lot[it['lot_key']]['lng'] = it['lng']
out = []
for i, it in enumerate(by_lot.values()):
    lat, lng = it.get('lat'), it.get('lng')
    src = 'API'
    addr = (it.get('address_norm') or it.get('address_raw') or '').strip()
    if lat is None:
        if not addr:
            out.append({'lot': it['lot_key'], 'addr': '', 'fp': round((it.get('floor_price') or 0) / 10000),
                        'full': it.get('is_full'), 'date': it.get('sale_date'), 'zones': [], 'why': '無地址'})
            print(f"[{i+1}/34]  無地址 {it['lot_key']}"); continue
        g = door_geo(addr)
        if g:
            lat, lng, src = g
        else:
            time.sleep(1.2)
            p = photon(addr)
            if p:
                lat, lng, src = p[0], p[1], 'Photon'
    zs = [nm for nm, P in ZONES if lat and in_poly((lng, lat), [(b, a) for a, b in P])] if lat else []
    fp = round((it.get('floor_price') or 0) / 10000)
    rec = dict(lot=it['lot_key'], addr=addr, fp=fp, full=it.get('is_full'), date=it.get('sale_date'),
               zones=zs, src=src, round=it.get('sale_round'), deliver=(it.get('delivery') or {}).get('label'))
    out.append(rec)
    print(f"[{i+1}/34]{'★區內' if zs else '  外 '} {addr[:30]:<32} {fp}萬 full={rec['full']} {','.join(zs) or '-'} ({src})")
    time.sleep(0.35)
json.dump(out, open(B + '/auc34_zone.json', 'w'), ensure_ascii=False, indent=1)
inzone = [r for r in out if r.get('zones')]
print('\n區內共', len(inzone), '件；底價≤3000萬:', [(r['addr'], r['fp'], r['full']) for r in inzone if r['fp'] <= 3000])
