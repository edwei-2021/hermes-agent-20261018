# 5A-4b 591：待售＝中山全量列表→公寓且樓層2/3/4→詳情pin→範圍；出租＝live池 套房≤10坪→範圍
import requests, json, math, time, os, sys
sys.path.insert(0, '/home/kevin/Task5/scripts/t5a4b')
import geolib2 as G
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/', 'Accept': 'application/json'}
L = 'https://bff-house.591.com.tw/v1/web/sale/list'
DT = 'https://bff-house.591.com.tw/v1/web/sale/detail'
D = '/home/kevin/Task5/data/t5a4/'
pins = json.load(open(D + 'pin_cache.json'))

def floor_first(fl):
    m = __import__('re').match(r'^(\d+)', str(fl or '').strip())
    return int(m.group(1)) if m else None

# ── 待售 ──
items = {}
off = 0
while True:
    j = None
    for a in range(5):
        try:
            r = requests.get(L, params={'type': 2, 'category': 1, 'regionid': 1, 'section': 3,
                                        'firstRow': off, 'shType': 'list', 'sort': 1}, headers=H, timeout=25)
            j = r.json(); break
        except Exception:
            time.sleep(2 + a * 2)
    if j is None or j.get('status') != 1:
        print('GIVEUP', off); break
    hl = (j.get('data') or {}).get('house_list') or []
    if not hl: break
    for it in hl:
        items[str(it['houseid'])] = it
    off += len(hl)
    if off % 300 == 0: print('scanned', off, flush=True)
    time.sleep(0.3)
json.dump(list(items.values()), open(D + 'sale_pool_v2.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('中山掛牌全量', len(items))

cand = {}
for hid, it in items.items():
    if it.get('shape_name') != '公寓': continue
    f = floor_first(it.get('floor'))
    if f not in (2, 3, 4): continue
    cand[hid] = it
print('公寓2/3/4樓候選', len(cand))

det = {}
for k, hid in enumerate(cand):
    if hid in pins: continue
    j = None
    for a in range(4):
        try:
            r = requests.get(DT, params={'id': hid}, headers=H, timeout=25)
            j = r.json(); break
        except Exception:
            time.sleep(1.5 + a * 2)
    if j and j.get('status') == 1:
        d = j.get('data') or {}
        loc = d.get('location') or {}
        la, ln_ = loc.get('lat'), loc.get('lng')
        det[hid] = {'state': d.get('status'), 'addr': d.get('address') or '', 'lat': la, 'lng': ln_,
                    'qz': d.get('building_area') or d.get('area'), 'td': d.get('land_area'),
                    'floor': d.get('floor'), 'age': d.get('year'), 'purpose': d.get('purpose'),
                    'shape': d.get('shape'), 'renting': d.get('is_renting')}
        if la and ln_: pins[hid] = [la, ln_]
    else:
        det[hid] = {'state': None}
    if (k + 1) % 40 == 0: print('det', k + 1, '/', len(cand), flush=True)
    time.sleep(0.3)
json.dump(pins, open(D + 'pin_cache.json', 'w'))

out = []
for hid, it in cand.items():
    p = pins.get(hid)
    d = det.get(hid, {})
    if not p: p = [d.get('lat'), d.get('lng')]
    if not (p and p[0] and p[1]):
        out.append({'id': hid, '範圍': '無pin', '距離m': None, '標題': it.get('title'), '地址': d.get('addr') or it.get('address'),
                    '總價萬': it.get('price'), '單價萬坪': it.get('unitprice'), '權狀坪': it.get('area'),
                    '樓層': it.get('floor'), '型態': it.get('shape_name'), '格局': it.get('room'), '屋齡': it.get('houseage'),
                    '社区': it.get('community_name'), 'url': f"https://m.591.com.tw/v2/sale/{hid}"})
        continue
    tag, dd = G.area(p[0], p[1])
    if not tag: continue
    qz = d.get('qz') if d else None; td = d.get('td') if d else None
    out.append({'id': hid, '範圍': tag, '距離m': dd, '標題': it.get('title'),
                '地址': (d.get('addr') or it.get('address') or it.get('street_name')),
                '總價萬': it.get('price'), '單價萬坪': it.get('unitprice'),
                '權狀坪': (qz or {}).get('building') if isinstance(qz, dict) else (qz or it.get('area')),
                '土地坪': (td or {}).get('land') if isinstance(td, dict) else td,
                '樓層': (d.get('floor') if d else None) or it.get('floor'), '型態': it.get('shape_name'),
                '格局': it.get('room'), '屋齡': it.get('houseage'), '社区': it.get('community_name'),
                '車位': it.get('has_carport'), 'is_renting': (d or {}).get('renting'),
                'url': f"https://m.591.com.tw/v2/sale/{hid}"})
out.sort(key=lambda x: (x['距離m'] is None, x['距離m'] or 0))
json.dump(out, open(D + 'sale591_v2.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('591待售 範圍內公寓2-4F:', len(out))

# ── 出租 ──
rout = []
for ln in open('/home/kevin/Task5/data/t5a1120/rent_live_pool.jsonl', encoding='utf-8'):
    d = json.loads(ln)
    if d.get('sec') != '中山區' or not d.get('lat'): continue
    kind = d.get('kind') or ''
    if '套房' not in kind: continue
    pg = d.get('ping')
    if pg is None or pg > 10: continue
    tag, dd = G.area(d['lat'], d['lng'])
    if not tag: continue
    shp = d.get('shape') or ''
    rout.append({'id': d['id'], '範圍': tag, '距離m': dd, '型態': kind, '建物': shp, '符合公寓': shp == '公寓',
                 '月租': d.get('rent'), '坪': pg, '格局': d.get('layout'), '地址': d.get('addr'),
                 '刊登天': d.get('age_days'), 'url': f"https://rent.591.com.tw/rent-detail-{d['id']}.html"})
rout.sort(key=lambda x: (not x['符合公寓'], x['距離m']))
json.dump(rout, open(D + 'rent591_v2.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('591出租 範圍內套房≤10坪:', len(rout), '其中公寓:', sum(1 for x in rout if x['符合公寓']))
