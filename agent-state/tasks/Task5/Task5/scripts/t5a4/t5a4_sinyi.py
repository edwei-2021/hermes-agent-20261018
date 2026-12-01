# 任務5A-4 ③信義房屋：sale 池街名候選→詳情座標→300m；指定 1906UZ/5152MB 必查；rent 池路段候選→houseno詳情＋門牌定位
import json, os, re, time, unicodedata, math, csv
import requests
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'}
CLAT, CLNG = 25.0517485, 121.5433763
D = os.path.expanduser('~/Task5/data/t5a4/')
def N(s): return unicodedata.normalize('NFKC', (s or '')).replace(' ', '')
def dist(lat, lng): return math.hypot((lat - CLAT) * 111320, (lng - CLNG) * 100640)

lanes = json.load(open(D + 'lanes300.json'))
ROADS = set()
for k in lanes: ROADS.add(k['road'])
STEMS = {re.sub(r'([一二三四五六七八九])段$', '', r) for r in ROADS}
print('路段詞', sorted(STEMS))

# 門牌定位索引（台北市 CSV）
door = {}; lanemin = {}
for row in csv.reader(open('/mnt/d/h-data/geo/tpe_door_202611.csv', encoding='utf-8')):
    if len(row) < 11 or not row[9]: continue
    try: e, n = float(row[9]), float(row[10])
    except: continue
    road, lane, nong, hao = N(row[4]), N(row[6]), N(row[7]), N(row[8])
    key = (row[1], road, lane, nong)
    m = re.match(r'(\d+)號', hao)
    if m and row[1] == '63000040':
        door.setdefault((road, lane, nong), {})[int(m.group(1))] = (e, n)
        lanemin.setdefault((road, lane), []).append((e, n))
def tm2ll(e, n):
    import sys; sys.path.insert(0, os.path.expanduser('~/Task3/scripts/tsmc5'))
    from doorlib import tm2_to_wgs
    return tm2_to_wgs(e, n)

def geo_addr(addr):  # '中山區X路Y巷Z弄W號' 或路段 → (lat,lng,精確度)
    a = N(addr)
    m = re.search(r'([一-龥]{2,8}(?:路|街|道)(?:[一二三四五六七八九]段)?)(\d+巷)?(?:(\d+)弄)?(?:(\d+)號)?', a)
    if not m: return None
    road, lane, nong, hao = m.group(1), (m.group(2) or ''), (m.group(3) or ''), m.group(4)
    if hao and lane and (road, lane, nong) in door and int(hao) in door[(road, lane, nong)]:
        e, n = door[(road, lane, nong)][int(hao)]
        la, ln = tm2ll(e, n); return (la, ln, '門牌')
    if lane and (road, lane) in lanemin:
        es = [x[0] for x in lanemin[(road, lane)]]; ns = [x[1] for x in lanemin[(road, lane)]]
        la, ln = tm2ll(sum(es)/len(es), sum(ns)/len(ns)); return (la, ln, '巷中點')
    if (road, '') in lanemin:
        es = [x[0] for x in lanemin[(road, '')]]; ns = [x[1] for x in lanemin[(road, '')]]
        la, ln = tm2ll(sum(es)/len(es), sum(ns)/len(ns)); return (la, ln, '路段中點')
    return None

# ---- 待售 ----
sypin = {}
for fp in [os.path.expanduser('~/Task5/data/t5a1120/sinyi_detail.jsonl'), D + 'sy_detail_t5a4.jsonl']:
    if os.path.exists(fp):
        for ln in open(fp, encoding='utf-8'):
            try: r = json.loads(ln); sypin[r['code']] = r
            except: pass
cand = {}
for ln in open(os.path.expanduser('~/Task3/data/sinyi/台北市_sale.jsonl'), encoding='utf-8'):
    r = json.loads(ln)
    if r.get('section_name') != '中山區': continue
    st = N(r.get('street') or '')
    if any(st.startswith(s) or s.startswith(st) for s in STEMS if st):
        cand[r['code']] = r
for extra in ('1906UZ', '5152MB'):
    if extra not in cand: cand[extra] = {'code': extra, 'section_name': '中山區', '指定': 1}
print('信義sale候選', len(cand))
f = open(D + 'sy_detail_t5a4.jsonl', 'a', buffering=1)
sale = []
for n, (code, r) in enumerate(cand.items(), 1):
    v = sypin.get(code)
    if v is None:
        v = {'code': code}
        try:
            h = requests.get(f'https://www.sinyi.com.tw/buy/house/{code}', headers=H, timeout=25).text
            t = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '|', h))
            m = re.search(r'"lat":\s*"?([\d.]+)"?[,;]\s*"lng":\s*"?([\d.]+)"?', h) or \
                re.search(r'lat=([\d.]{7,})[^0-9]{0,4}lng=([\d.]{7,})', h) or \
                re.search(r'latitude[^\d]{0,4}([\d.]{7,})[^\d]{1,8}longitude[^\d]{0,4}([\d.]{7,})', h)
            if m:
                la, ln_ = float(m.group(1)), float(m.group(2))
                if 24 < la < 26.5 and 119 < ln_ < 122.5: v['lat'], v['lng'] = la, ln_
            tf = re.search(r'樓層[：:]?\s*([-\dA-Za-z級]{1,6})\s*/\s*共?(\d{1,3})\s*樓', t)
            if tf: v['floor'] = f'{tf.group(1)}/{tf.group(2)}'
            lay = re.search(r'格局[：:]?\s*([0-9一二兩三四五]房[0-9一二兩三四五]廳)?', t)
            if lay: v['lay'] = lay.group(1)
            v['lift'] = ('電梯' in t)
            v['ok'] = 1
        except Exception as e:
            v['err'] = str(e)[:60]
        f.write(json.dumps(v, ensure_ascii=False) + '\n'); sypin[code] = v
        time.sleep(0.9)
    if not v.get('lat'): continue
    dd = dist(v['lat'], v['lng'])
    if dd <= 330:
        sale.append({'code': code, '距離m': round(dd), '價格萬': r.get('price'), '坪': r.get('area'),
                     '建物': r.get('build_purpose'), '屋齡': r.get('houseage'), '地址': r.get('address'),
                     '標題': (r.get('title') or '')[:60], '格局': v.get('lay'), '樓層': v.get('floor'),
                     '電梯': v.get('lift'), '協力': r.get('is_coop'), '指定': r.get('指定', 0),
                     'url': f'https://www.sinyi.com.tw/buy/house/{code}'})
sale.sort(key=lambda x: x['距離m'])
json.dump(sale, open(D + 'sinyi_sale_300m.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('信義待售 300m(±30)', len(sale))

# ---- 出租 ----
rcand = {}
for ln in open(os.path.expanduser('~/Task3/data/sinyi/台北市_rent.jsonl'), encoding='utf-8'):
    r = json.loads(ln)
    if r.get('district') != '中山區': continue
    a = N(r.get('address') or '') + N(r.get('title') or '')
    if any(s in a for s in STEMS):
        rcand[r['code']] = r
print('信義rent候選', len(rcand))
sys_path_done = {}
rentfp = D + 'sy_rent_300m.json'
rent = []
for n, (code, r) in enumerate(rcand.items(), 1):
    try:
        h = requests.get(f'https://www.sinyi.com.tw/rent/houseno/{code}', headers=H, timeout=25).text
        tt = re.search(r'<title>([^<]*)</title>', h)
        title = (tt.group(1) if tt else '').strip()
        mp = re.search(r'租金([\d,，]+)', title) or re.search(r'([\d,]{2,})\s*元/月', h)
        mp2 = re.search(r'坪數[：:]\s*([\d.]+)\s*坪', h)
        tf = re.search(r'樓層[：:]\s*([^\s<|/]{1,12})/共(\d+)樓', h)
        ad = re.search(r'[一-龥]{2,6}市([一-龥]{2,6}區[一-龥0-9\-]{2,30}?(?:路|街|巷|道)[一-龥0-9\-]{0,15})', h)
        g = geo_addr((ad.group(1) if ad else (r.get('address') or '')))
        price = int((mp.group(1).replace(',', '').replace('，', ''))) if mp else None
        if g:
            dd = dist(g[0], g[1])
            if dd <= 300 and price:
                rent.append({'code': code, '距離m': round(dd), '定位': g[2], '月租': price,
                             '坪': float(mp2.group(1)) if mp2 else None,
                             '樓層': f"{tf.group(1)}/{tf.group(2)}" if tf else '',
                             '地址': (ad.group(1) if ad else r.get('address')), '標題': title[:60],
                             'url': f'https://www.sinyi.com.tw/rent/houseno/{code}'})
    except Exception:
        pass
    if n % 25 == 0: print('SYrent', n, '/', len(rcand), flush=True)
    time.sleep(0.5)
rent.sort(key=lambda x: x['距離m'])
json.dump(rent, open(D + 'sinyi_rent_300m.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('信義租 300m', len(rent))
print('T5A4_SINYI_DONE')
