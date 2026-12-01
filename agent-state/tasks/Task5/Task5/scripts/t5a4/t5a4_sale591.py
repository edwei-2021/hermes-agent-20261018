# 任務5A-4 ①591待售：中山區全量列表(BFF firstRow) → 300m圈（pin快取＋補抓），完整不过滤
import requests, json, math, time, os, unicodedata, re
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/', 'Accept': 'application/json'}
U = 'https://bff-house.591.com.tw/v1/web/sale/list'
D = 'https://bff-house.591.com.tw/v1/web/sale/detail'
CLAT, CLNG = 25.0517485, 121.5433763
D = os.path.expanduser('~/Task5/data/t5a4/')

def N(s): return unicodedata.normalize('NFKC', (s or '')).replace(' ', '')
def dist(lat, lng):
    return math.hypot((lat - CLAT) * 111320, (lng - CLNG) * 100640)

pins = json.load(open(D + 'pin_cache.json'))
# pin cache: det_1120_* 等
import glob
for fp in glob.glob(os.path.expanduser('~/Task5/data/t5a1120/det_*.jsonl')):
    for ln in open(fp, encoding='utf-8'):
        try: d = json.loads(ln)
        except: continue
        if d.get('lat') and d.get('lng'):
            pins[str(d['id'])] = [d['lat'], d['lng']]
print('pin cache', len(pins))

items = {}
off = 0
while True:
    j = None
    for a in range(5):
        try:
            r = requests.get(U, params={'type': 2, 'category': 1, 'regionid': 1, 'section': 3,
                                        'firstRow': off, 'shType': 'list', 'sort': 1}, headers=H, timeout=25)
            j = r.json(); break
        except Exception:
            time.sleep(2 + a * 2)
    if j is None or j.get('status') != 1:
        print('GIVEUP', off); break
    hl = (j.get('data') or {}).get('house_list') or []
    if not hl: break
    for it in hl:
        if it.get('is_pro_advertisement') == '1' or it.get('label') == 1 and not it.get('houseage') and it.get('type') == 8:
            pass
        items[str(it['houseid'])] = it
    off += len(hl)
    if off % 300 == 0: print('scanned', off, flush=True)
    time.sleep(0.35)
print('中山區掛牌(去重)', len(items))

# 補抓無 pin 件
todo = [i for i in items if i not in pins]
print('需補 pin', len(todo))
det = {}
for k, hid in enumerate(todo):
    j = None
    for a in range(4):
        try:
            r = requests.get(D, params={'id': hid}, headers=H, timeout=25)
            j = r.json(); break
        except Exception:
            time.sleep(1.5 + a * 2)
    if j and j.get('status') == 1:
        d = j.get('data') or {}
        loc = d.get('location') or {}
        la, ln_ = loc.get('lat'), loc.get('lng')
        det[hid] = {'state': d.get('status'), 'addr': (d.get('address') or ''), 'lat': la, 'lng': ln_,
                    'qz': d.get('building_area') or d.get('area'), 'td': d.get('land_area'),
                    'floor': d.get('floor'), 'age': d.get('year'), 'purpose': d.get('purpose'),
                    'shape': d.get('shape'), 'post_days': d.get('post_days') or d.get('posttime'),
                    'renting': d.get('is_renting')}
        if la and ln_: pins[hid] = [la, ln_]
    else:
        det[hid] = {'state': None}
    if (k + 1) % 40 == 0: print('pin', k + 1, '/', len(todo), flush=True)
    time.sleep(0.3)
json.dump(pins, open(D + 'pin_cache.json', 'w'))

out = []
for hid, it in items.items():
    p = pins.get(hid)
    if not p: continue
    dd = dist(p[0], p[1])
    if dd > 300: continue
    d = det.get(hid, {})
    out.append({'id': hid, '距離m': round(dd), '標題': it.get('title'), '區': it.get('section_name'),
                '地址': d.get('addr') or it.get('address') or it.get('street_name'),
                '總價萬': it.get('price'), '單價萬坪': it.get('unitprice'),
                '權狀坪': (d.get('qz') or {}).get('building') if isinstance(d.get('qz'), dict) else d.get('qz') or it.get('area'),
                '土地坪': (d.get('td') or {}).get('land') if isinstance(d.get('td'), dict) else d.get('td'),
                '型態': it.get('build_purpose') or d.get('purpose'), '格局': it.get('room'),
                '樓層': d.get('floor') or it.get('floor'), '屋齡': it.get('houseage'),
                '社区': it.get('community_name'), '車位': it.get('has_carport'),
                '建案新房': it.get('is_newhouse'), 'is_renting': d.get('renting'),
                'url': f"https://m.591.com.tw/v2/sale/{hid}"})
out.sort(key=lambda x: x['距離m'])
json.dump(out, open(D + 'sale591_300m.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('591待售 300m 件數', len(out))
for x in out[:12]: print(x['距離m'], x['id'], x['地址'], x['總價萬'], x['型態'])
