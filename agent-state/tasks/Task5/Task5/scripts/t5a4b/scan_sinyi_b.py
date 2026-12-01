# 5A-4b 信義房屋：待售＝中山區公寓池(＋指定1906UZ/5152MB)→詳情 __NEXT_DATA__(detailData座標正典)→範圍×公寓×2-4樓
# 出租＝中山區 ≤10坪 套房池→詳情頁SSR欄位→geo定位→範圍
import requests, re, json, time, os, sys
sys.path.insert(0, '/home/kevin/Task5/scripts/t5a4b')
import geolib2 as G
N = G.N
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
H = {'User-Agent': UA, 'Accept-Language': 'zh-TW,zh;q=0.9'}
D = '/home/kevin/Task5/data/t5a4/'

# ── 待售 ──
cand = {}
for ln in open(os.path.expanduser('~/Task3/data/sinyi/台北市_sale.jsonl'), encoding='utf-8'):
    r = json.loads(ln)
    if r.get('section_name') != '中山區': continue
    if r.get('build_purpose') != '公寓': continue
    cand[r['code']] = r
for extra, tag in (('1906UZ', '指定'), ('5152MB', '指定')):
    if extra not in cand: cand[extra] = {'code': extra, '指定': tag}
print('信義sale候選', len(cand), flush=True)

cache = {}
cf = D + 'sy_detail_v2.jsonl'
if os.path.exists(cf):
    for ln in open(cf, encoding='utf-8'):
        v = json.loads(ln); cache[v['code']] = v
f = open(cf, 'a', buffering=1)
sale = []
for n, (code, r) in enumerate(cand.items(), 1):
    v = cache.get(code)
    if v is None:
        v = {'code': code}
        try:
            h = requests.get(f'https://www.sinyi.com.tw/buy/house/{code}', headers=H, timeout=25).text
            m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', h, re.S)
            if m:
                d = json.loads(m.group(1))
                buy = d['props']['initialReduxState']['buyReducer']
                dd = buy.get('detailData') or {}
                cd = buy.get('contentData') or {}
                la = dd.get('latitude') or cd.get('latitude')
                ln_ = dd.get('longitude') or cd.get('longitude')
                v.update({'lat': float(la) if la else None, 'lng': float(ln_) if ln_ else None,
                          'name': cd.get('name'), 'addr': cd.get('address'),
                          'total': cd.get('totalPrice'), 'uni': cd.get('uniPrice'),
                          'landUni': cd.get('landUniprice'), 'qz': cd.get('areaBuilding'),
                          'land': cd.get('areaLand'), 'floor': cd.get('floor'), 'floors': cd.get('floors'),
                          'lay': cd.get('totalLayout'), 'age': cd.get('age'),
                          'park': cd.get('isParking'), 'balcony': cd.get('isHasBalcony'),
                          'first': str(cd.get('firstDisplay') or '')[:10], 'ok': 1})
            else:
                v['err'] = 'no_next_data'
        except Exception as e:
            v['err'] = str(e)[:70]
        f.write(json.dumps(v, ensure_ascii=False) + '\n'); cache[code] = v
        time.sleep(0.7)
    if (n % 30 == 0): print('SY sale', n, '/', len(cand), flush=True)
    if not v.get('lat'): continue
    tag_, dd_m = G.area(v['lat'], v['lng'])
    forced = bool(r.get('指定'))
    fl = v.get('floor')
    try: fl_i = int(re.match(r'\d+', str(fl)).group(0))
    except Exception: fl_i = None
    if not tag_ and not forced: continue
    sale.append({'code': code, '範圍': tag_ or '外(指定)', '距離m': round(dd_m), '名稱': v.get('name'),
                 '地址': v.get('addr') or r.get('address'), '總價萬': v.get('total'), '單價': v.get('uni'),
                 '土地單價': v.get('landUni'), '權狀坪': v.get('qz'), '土地坪': v.get('land'),
                 '樓層': f"{v.get('floor')}/{v.get('floors')}", '樓層數': fl_i, '格局': v.get('lay'),
                 '屋齡': v.get('age') or r.get('houseage'), '建物': r.get('build_purpose') or '?',
                 '車位': v.get('park'), '上架': v.get('first'), '協力': r.get('is_coop', ''),
                 '指定': r.get('指定', ''), 'url': f'https://www.sinyi.com.tw/buy/house/{code}'})
sale.sort(key=lambda x: x['距離m'])
json.dump(sale, open(D + 'sinyi_sale_v2.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('信義待售 範圍內(公寓池)＋指定:', len(sale))

# ── 出租 ──
rcand = {}
for ln in open(os.path.expanduser('~/Task3/data/sinyi/台北市_rent.jsonl'), encoding='utf-8'):
    r = json.loads(ln)
    if r.get('district') != '中山區': continue
    if (r.get('ping') or 99) > 10: continue
    a = N(str(r.get('address') or '') + str(r.get('title') or ''))
    if '套房' not in a: continue
    rcand[r['code']] = r
print('信義rent候選(中山套房≤10坪)', len(rcand), flush=True)
rent = []
rf = D + 'sy_rent_detail_v2.jsonl'
rcache = {}
if os.path.exists(rf):
    for ln in open(rf, encoding='utf-8'):
        v = json.loads(ln); rcache[v['code']] = v
rfh = open(rf, 'a', buffering=1)
for n, (code, r) in enumerate(rcand.items(), 1):
    v = rcache.get(code)
    if v is None:
        v = {'code': code}
        try:
            h = requests.get(f'https://www.sinyi.com.tw/rent/houseno/{code}', headers=H, timeout=25).text
            tt = re.search(r'<title>([^<]*)</title>', h)
            title = (tt.group(1) if tt else '').strip()
            mp = re.search(r'租金([\d,，]+)', title)
            mp2 = re.search(r'坪數[：:]\s*([\d.]+)\s*坪', h)
            tf = re.search(r'樓層[：:]\s*([^\s<|/]{1,12})/共(\d+)樓', h)
            ad = re.search(r'[一-龥]{2,4}市(中山區[一-龥0-9\-]{2,30}?(?:路|街|道)(?:[一二三四]段)?[一-龥0-9\-]{0,15}(?:巷[一-龥0-9\-]{1,10})?(?:弄[一-龥0-9\-]{1,8})?(?:之?[一-龥0-9\-]{0,8}號)?)', h)
            kind = ''
            for k in ('獨立套房', '分租套房', '共彈套房', '套房'):
                if k in h: kind = k; break
            v.update({'title': title[:80], 'price': int(mp.group(1).replace(',', '').replace('，', '')) if mp else None,
                      'ping': float(mp2.group(1)) if mp2 else r.get('ping'),
                      'floor': f"{tf.group(1)}/{tf.group(2)}F" if tf else '',
                      'addr': ad.group(1) if ad else (r.get('address') or ''), 'kind': kind, 'ok': 1})
        except Exception as e:
            v['err'] = str(e)[:60]
        rfh.write(json.dumps(v, ensure_ascii=False) + '\n'); rcache[code] = v
        time.sleep(0.6)
    if n % 20 == 0: print('SY rent', n, '/', len(rcand), flush=True)
    if v.get('price') is None: continue
    g = G.geo(v.get('addr') or '')
    if not g: continue
    tag_, dd_m = G.area(g[0], g[1])
    if not tag_: continue
    pg = v.get('ping') or r.get('ping')
    if pg and pg > 10: continue
    rent.append({'code': code, '範圍': tag_, '距離m': round(dd_m), '定位': g[2], '月租': v.get('price'),
                 '坪': pg, '型態': v.get('kind'), '樓層': v.get('floor'),
                 '地址': v.get('addr'), '標題': v.get('title', '')[:60],
                 'url': f'https://www.sinyi.com.tw/rent/houseno/{code}'})
rent.sort(key=lambda x: x['距離m'])
json.dump(rent, open(D + 'sinyi_rent_v2.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('信義出租 範圍內套房≤10坪:', len(rent))
