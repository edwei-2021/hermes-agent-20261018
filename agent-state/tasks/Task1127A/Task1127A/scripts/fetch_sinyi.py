# 1127A 來源2 信義房屋：池9區→公寓待售(權狀≥15)/套房≤10出租→詳情座標→3km（快取種子5A-4b）
import sys, os, json, time, re
sys.path.insert(0, os.path.expanduser('~/Task1127A/scripts'))
from t1127lib import *
dohpatch()
POOL_S = os.path.expanduser('~/Task3/data/sinyi/台北市_sale.jsonl')
POOL_R = os.path.expanduser('~/Task3/data/sinyi/台北市_rent.jsonl')

def load_cache(fn_seeds, fn_own):
    c = {}
    for f_ in fn_seeds + [fn_own]:
        if os.path.exists(f_):
            for ln in open(f_, encoding='utf-8'):
                try:
                    v = json.loads(ln); c[v['code']] = v
                except Exception:
                    pass
    return c

# 待售：池篩公寓（先寬：公寓；於詳情驗權狀≥15）
cand = {}
for ln in open(POOL_S, encoding='utf-8'):
    r = json.loads(ln)
    sec = r.get('section_name') or r.get('district')
    if sec not in DISTRICTS:
        continue
    if r.get('build_purpose') != '公寓':
        continue
    cand[r['code']] = r
print('信義sale候選(9區公寓)', len(cand), flush=True)
own = D + 'sy_sale_detail.jsonl'
cache = load_cache(['/home/kevin/Task5/data/t5a4/sy_detail_v2.jsonl'], own)
fh = open(own, 'a', buffering=1)
import requests
from concurrent.futures import ThreadPoolExecutor
import threading
LK = threading.Lock()
H = {'User-Agent': UA, 'Accept-Language': 'zh-TW,zh;q=0.9'}
def fetch_sale(code):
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
                      'addr': cd.get('address'), 'total': cd.get('totalPrice'), 'uni': cd.get('uniPrice'),
                      'qz': cd.get('areaBuilding'), 'land': cd.get('areaLand'),
                      'floor': cd.get('floor'), 'floors': cd.get('floors'), 'lay': cd.get('totalLayout'),
                      'age': cd.get('age'), 'first': str(cd.get('firstDisplay') or '')[:10], 'ok': 1})
        else:
            v['err'] = 'no_next_data'
    except Exception as e:
        v['err'] = str(e)[:60]
    with LK:
        fh.write(json.dumps(v, ensure_ascii=False) + '\n'); cache[code] = v
    return v
todo = [c for c in cand if c not in cache]
print('SY sale 待抓', len(todo), '/', len(cand), flush=True)
with ThreadPoolExecutor(8) as ex:
    list(ex.map(fetch_sale, todo))
sale = []
for n, (code, r) in enumerate(cand.items(), 1):
    v = cache.get(code) or {}
    if not v.get('lat'):
        continue
    dm, ok = in3k(v['lat'], v['lng'])
    if not ok:
        continue
    qz = v.get('qz')
    try:
        qz = float(str(qz).replace(',', ''))
    except Exception:
        qz = None
    if qz is not None and qz < 15:
        continue
    sale.append({'code': code, '來源': '信義', '地址': v.get('addr') or r.get('address'), '總價萬': v.get('total'),
                 '權狀坪': qz, '土地坪': v.get('land'), '單價': v.get('uni'),
                 '樓層': f"{v.get('floor')}/{v.get('floors')}", '格局': v.get('lay'),
                 '屋齡': v.get('age') or r.get('houseage'), '上架': v.get('first'), '距離m': dm,
                 'url': f'https://www.sinyi.com.tw/buy/house/{code}'})
sale.sort(key=lambda x: x['距離m'])
save_json(sale, D + 'sale_sinyi.json')
print('信義 公寓≥15 3km:', len(sale), flush=True)

# 出租：池套房≤10
rcand = {}
for ln in open(POOL_R, encoding='utf-8'):
    r = json.loads(ln)
    if (r.get('district') or r.get('section_name')) not in DISTRICTS:
        continue
    if (r.get('ping') or 99) > 10:
        continue
    a = N(str(r.get('address') or '') + str(r.get('title') or ''))
    if '套房' not in a:
        continue
    rcand[r['code']] = r
print('信義rent候選(9區套房≤10)', len(rcand), flush=True)
ownr = D + 'sy_rent_detail.jsonl'
rcache = load_cache(['/home/kevin/Task5/data/t5a4/sy_rent_detail_v2.jsonl'], ownr)
rfh = open(ownr, 'a', buffering=1)
rent = []
def fetch_rent(code):
    v = {'code': code}
    try:
        h = requests.get(f'https://www.sinyi.com.tw/rent/houseno/{code}', headers=H, timeout=25).text
        tt = re.search(r'<title>([^<]*)</title>', h)
        title = (tt.group(1) if tt else '').strip()
        mp = re.search(r'租金([\d,，]+)', title)
        mp2 = re.search(r'坪數[：:]\s*([\d.]+)\s*坪', h)
        tf = re.search(r'樓層[：:]\s*([^\s<|/]{1,12})/共(\d+)樓', h)
        ad = re.search(r'[一-龥]{2,4}市([一-龥0-9\-]{2,4}區[一-龥0-9\-]{2,30}?(?:路|街|道)(?:[一二三四]段)?[一-龥0-9\-]{0,15}(?:巷[一-龥0-9\-]{1,10})?(?:弄[一-龥0-9\-]{1,8})?(?:之?[一-龥0-9\-]{0,8}號)?)', h)
        kind = ''
        for k in ('獨立套房', '分租套房', '雅房', '套房'):
            if k in h:
                kind = k
                break
        v.update({'title': title[:80], 'price': int(mp.group(1).replace(',', '').replace('，', '')) if mp else None,
                  'ping': float(mp2.group(1)) if mp2 else rcand[code].get('ping'),
                  'floor': f"{tf.group(1)}/{tf.group(2)}F" if tf else '',
                  'addr': ad.group(1) if ad else (rcand[code].get('address') or ''), 'kind': kind, 'ok': 1})
    except Exception as e:
        v['err'] = str(e)[:60]
    with LK:
        rfh.write(json.dumps(v, ensure_ascii=False) + '\n'); rcache[code] = v
    return v
rtodo = [c for c in rcand if c not in rcache]
print('SY rent 待抓', len(rtodo), '/', len(rcand), flush=True)
with ThreadPoolExecutor(8) as ex:
    list(ex.map(fetch_rent, rtodo))
for n, (code, r) in enumerate(rcand.items(), 1):
    v = rcache.get(code) or {}
    if v.get('price') is None:
        continue
    pg = v.get('ping') or r.get('ping')
    if pg and pg > 10:
        continue
    g = geo(v.get('addr') or '')
    if not g:
        continue
    dm, ok = in3k(g[0], g[1])
    if not ok:
        continue
    rent.append({'code': code, '來源': '信義', '型態': v.get('kind'), '月租': v.get('price'), '坪': pg,
                 '每坪': round(v.get('price') / pg) if pg else None, '樓層': v.get('floor'),
                 '地址': v.get('addr'), '距離m': dm, '定位': g[2],
                 'url': f'https://www.sinyi.com.tw/rent/houseno/{code}'})
rent.sort(key=lambda x: x['距離m'])
save_json(rent, D + 'rent_sinyi.json')
print('信義 套房≤10 3km:', len(rent))
