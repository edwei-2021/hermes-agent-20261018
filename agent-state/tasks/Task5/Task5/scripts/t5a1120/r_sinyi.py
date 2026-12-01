# 信義房屋Ⓢ 章：池＝sinyi 台北市_sale.jsonl → 同規則篩選 → 詳情頁取座標/電梯/格局/樓層 → 段入三區 → 輸出
import json, os, re, sys, time, unicodedata
import requests
sys.path.insert(0, os.path.expanduser('~/Task3/scripts/sinyi'))
B = os.path.expanduser('~/Task5/data/t5a1120')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'}
VICE = re.compile(r'店面|店辦|店住|商辦|辦公|工業|倉庫|車位|陽台外推|陽台加窗|增建|違建|頂加|套房|雅房|整層出租|出租中|包租|代管|月租|月收|收租')
ROOMS = {'二', '兩', '三', '四', '五', '2', '3', '4', '5'}
Z1 = ('Z1大同中山松山', 25.0543, 25.0929, 121.5060, 121.5717)
Z2 = ('Z2信義北', 25.0345, 25.0441, 121.5593, 121.5753)
Z3 = ('Z3三多', 25.0113, 25.0266, 121.5220, 121.5530)
ZONES = [Z1, Z2, Z3]

def zone_of(la, ln):
    out = []
    for nm, a0, a1, b0, b1 in ZONES:
        if a0 - 0.0009 <= la <= a1 + 0.0009 and b0 - 0.0009 <= ln <= b1 + 0.0009:
            out.append(nm)
    return out

cand = []
for ln in open(os.path.expanduser('~/Task3/data/sinyi/台北市_sale.jsonl'), encoding='utf-8'):
    r = json.loads(ln)
    bp = r.get('build_purpose') or ''
    price = r.get('price') or 0
    area = r.get('area') or 0
    if not price or not area or price > 3000 or area <= 0:
        continue
    if bp not in ('公寓', '大樓', '華廈', '别墅', '別墅'):
        continue
    if VICE.search((r.get('title') or '') + (r.get('address') or '')):
        continue
    unit = price * 10000 / area
    if unit > 1150000:
        continue
    if bp == '公寓':
        if area < 18:
            continue
        grp = 'A'
    else:
        if area <= 15:
            continue
        grp = 'B'
    cand.append({'code': r['code'], 'grp': grp, 'price': price, 'qz': area, 'unit': unit,
                 'purpose': bp, 'age': r.get('houseage'), 'addr': r.get('address'),
                 'district': r.get('section_name'), 'title': r.get('title'),
                 'url': r.get('url'), 'coop': r.get('is_coop')})
print('SY候選', len(cand), flush=True)
done = {}
fp = B + '/sinyi_detail.jsonl'
if os.path.exists(fp):
    for ln in open(fp, encoding='utf-8'):
        try:
            r = json.loads(ln); done[r['code']] = r
        except Exception:
            pass
f = open(fp, 'a', buffering=1)
for n, c in enumerate(cand, 1):
    code = c['code']
    if code not in done:
        v = {'code': code}
        try:
            h = requests.get(f'https://www.sinyi.com.tw/buy/house/{code}', headers=H, timeout=25).text
            t = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '|', h))
            m = re.search(r'"lat":\s*"?([\d.]+)"?[,;]\s*"lng":\s*"?([\d.]+)"?', h) or \
                re.search(r'lat=([\d.]{7,})[^0-9]{0,4}lng=([\d.]{7,})', h) or \
                re.search(r'latitude[^\d]{0,4}([\d.]{7,})[^\d]{1,8}longitude[^\d]{0,4}([\d.]{7,})', h)
            if m:
                la, ln_ = float(m.group(1)), float(m.group(2))
                if 24 < la < 26.5 and 119 < ln_ < 122.5:
                    v['lat'], v['lng'] = la, ln_
            tf = re.search(r'樓層[：:]?\s*([-\dA-Za-z級]{1,6})\s*/\s*共?(\d{1,3})\s*樓', t)
            if tf:
                v['floor'] = f'{tf.group(1)}/{tf.group(2)}'
            lay = re.search(r'格局[：:]?\s*([0-9一二兩三四五]房[0-9一二兩三四五]廳)?', t)
            if lay:
                v['lay'] = lay.group(1)
            rm = re.search(r'([0-9一二兩三四五])房', t)
            if rm:
                v['room'] = rm.group(1)
            v['lift'] = ('電梯' in t and re.search(r'電梯[：:]?\s*(有|是)', t) is not None) or '電梯' in (c.get('title') or '')
            age = re.search(r'([0-9]{1,2}\.[0-9])年', t)
            if age:
                v['age2'] = float(age.group(1))
            v['ok'] = 1
        except Exception as e:
            v['err'] = str(e)[:60]
        f.write(json.dumps(v, ensure_ascii=False) + '\n')
        done[code] = v
        if n % 20 == 0:
            print(f'SY {n}/{len(cand)}', flush=True)
        time.sleep(1.0)
items, nozone, noelevB = [], 0, 0
for c in cand:
    d = done.get(c['code']) or {}
    la, ln_ = d.get('lat'), d.get('lng')
    if not la:
        continue
    zs = zone_of(la, ln_)
    if not zs:
        nozone += 1
        continue
    if c['grp'] == 'A':
        room = str(d.get('room') or '')
        if room and room not in ROOMS:
            continue
    else:
        if not d.get('lift'):
            noelevB += 1
            continue
        room = str(d.get('room') or d.get('lay') or '')
        if room and not any(k in room for k in ROOMS):
            continue
    items.append({'id': c['code'], 'grp': c['grp'], 'src': 'SY',
                  'zone': '+'.join(zs), 'district': c['district'], 'addr': c['addr'],
                  'price': c['price'], 'qz': round(c['qz'], 1), 'unit': int(c['unit']),
                  'age': d.get('age2') or c.get('age'), 'floor': d.get('floor') or '',
                  'lift': bool(d.get('lift')), 'purpose': c['purpose'], 'btype': '公寓' if c['grp'] == 'A' else ('華廈' if c['purpose'] in ('華廈', '别墅', '別墅') else '電梯大廈'),
                  'latlng': [la, ln_], 'url': c['url'], 'title': c['title'], 'coop': c.get('coop')})
json.dump(items, open(B + '/sinyi_items.json', 'w'), ensure_ascii=False)
print(f'SY_DONE 入章 {len(items)} (A{sum(1 for i in items if i["grp"]=="A")}/B{sum(1 for i in items if i["grp"]=="B")}) 區外 {nozone} B無電梯 {noelevB}')
