# 任務5A-4 ①591待售 v2：中山區列表→地址/快取pin 預篩候選→僅候補補pin→300m全列
import requests, json, math, time, os, unicodedata, re, glob, sys
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36',
     'Referer': 'https://sale.591.com.tw/', 'Accept': 'application/json'}
U = 'https://bff-house.591.com.tw/v1/web/sale/list'
D = 'https://bff-house.591.com.tw/v1/web/sale/detail'
CLAT, CLNG = 25.0517485, 121.5433763
OUT = os.path.expanduser('~/Task5/data/t5a4/')
def N(s): return unicodedata.normalize('NFKC', (s or '')).replace(' ', '')
def dist(lat, lng): return math.hypot((lat - CLAT) * 111320, (lng - CLNG) * 100640)

lanes = json.load(open(OUT + 'lanes300.json'))
LANESET = {(N(x['road']), N(x['lane'])) for x in lanes}
ROADS300 = {x['road'] for x in lanes}

pins = json.load(open(OUT + 'pin_cache.json'))
for fp in glob.glob(os.path.expanduser('~/Task5/data/t5a1120/det_*.jsonl')):
    for ln in open(fp, encoding='utf-8'):
        try: d = json.loads(ln)
        except: continue
        if d.get('lat') and d.get('lng'):
            pins.setdefault(str(d['id']), [d['lat'], d['lng']])
print('pin cache', len(pins))

items, off = {}, 0
while True:
    j = None
    for a in range(5):
        try:
            j = requests.get(U, params={'type': 2, 'category': 1, 'regionid': 1, 'section': 3,
                                        'firstRow': off, 'shType': 'list', 'sort': 1}, headers=H, timeout=25).json(); break
        except Exception:
            time.sleep(2 + a * 2)
    if not j or j.get('status') != 1:
        print('GIVEUP', off); break
    hl = (j.get('data') or {}).get('house_list') or []
    if not hl: break
    for it in hl: items[str(it['houseid'])] = it
    off += len(hl)
    if off % 600 == 0: print('scanned', off, flush=True)
    time.sleep(0.3)
print('中山區掛牌', len(items))

cand = {}
for hid, it in items.items():
    a = N(it.get('address') or '') + N(it.get('title') or '')[:0]
    m = re.match(r'(?:台北市)?(?:中山區)?([一-龥]{1,6}(?:路|街|道)(?:[一二三四五六七八九]段)?)(\d+巷)?(\d+弄)?', a)
    lk = None
    if m:
        road = m.group(1)
        if road in ROADS300:
            lk = True
    if lk:
        cand[hid] = 'addr'
    elif hid in pins and dist(*pins[hid]) <= 420:
        cand[hid] = 'pin'
print('候選', len(cand))

det = {}
for n, hid in enumerate(cand, 1):
    if hid in pins:
        pass
    j = None
    for a in range(3):
        try:
            r = requests.get(D, params={'id': hid}, headers=H, timeout=20)
            j = r.json(); break
        except Exception:
            time.sleep(1.5 + a * 2)
    if j and j.get('status') == 1:
        inf = j.get('info') or {}; loc = j.get('location') or {}; w = j.get('ware') or {}
        g = lambda sec, key: ((inf.get(sec) or {}).get(key) or {}).get('value')
        try:
            la, ln_ = float(loc.get('lat') or 0), float(loc.get('lng') or 0)
            if 24 < la < 26.5 and 119 < ln_ < 122.5:
                pins[hid] = [la, ln_]
        except Exception:
            pass
        det[hid] = {'state': w.get('state'), 'addr': g('2', 'zAddress') or '', 'qz': w.get('area'),
                    'td': w.get('groundarea'), 'floor': g('2', 'Floor') or '', 'age': g('1', 'HouseAge') or '',
                    'purpose': g('3', 'Purpose') or '', 'post_days': None,
                    'renting': g('3', 'IsRenting'), 'lay': g('2', 'Layout') or ''}
    time.sleep(0.4)
    if n % 40 == 0: print('det', n, '/', len(cand), flush=True)
json.dump(pins, open(OUT + 'pin_cache.json', 'w'))

out = []
for hid, it in items.items():
    p = pins.get(hid)
    if not p: continue
    dd = dist(p[0], p[1])
    if dd > 300: continue
    d = det.get(hid, {})
    st = d.get('state')
    out.append({'id': hid, '距離m': round(dd), '標題': (it.get('title') or '')[:40],
                '地址': d.get('addr') or it.get('address'), '總價萬': it.get('price'),
                '單價': it.get('unitprice') or it.get('unit'), '權狀坪': it.get('area') or d.get('qz'),
                '土地坪': d.get('td'), '型態': it.get('kind_name') or it.get('shape_name'),
                '格局': it.get('room'), '樓層': it.get('floor') or d.get('floor'), '屋齡': it.get('houseage'),
                '社區': it.get('community_name'), '車位': it.get('has_carport'),
                '狀態': st, '出租中': d.get('renting'), '刊登': it.get('posttime') or d.get('post_days'),
                'url': f"https://m.591.com.tw/v2/sale/{hid}"})
out.sort(key=lambda x: x['距離m'])
json.dump(out, open(OUT + 'sale591_300m.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('591待售 300m', len(out))
for x in out[:10]: print(x['距離m'], x['id'], x['地址'], x['總價萬'], x['型態'], x['狀態'])
print('SALE591_V2_DONE')
