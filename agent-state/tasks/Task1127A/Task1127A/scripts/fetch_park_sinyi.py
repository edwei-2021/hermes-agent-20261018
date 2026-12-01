# 1127A 車位來源2（Ed 12-01 新增）：信義車位（池 build_purpose=車位，面積/價格前置濾除含車位住宅）→詳情座標→3km池
import sys, os, json, time, re
sys.path.insert(0, os.path.expanduser('~/Task1127A/scripts'))
from t1127lib import *
dohpatch()
import requests
import threading
from concurrent.futures import ThreadPoolExecutor
POOL_S = os.path.expanduser('~/Task3/data/sinyi/台北市_sale.jsonl')

def norm_sec(s):
    s = (s or '').replace('市', '')
    return s if s in DISTRICTS else ''

cand = {}
for ln in open(POOL_S, encoding='utf-8'):
    r = json.loads(ln)
    if r.get('build_purpose') != '車位' or not norm_sec(r.get('section_name')):
        continue
    a, p = r.get('area'), r.get('price')
    if not (a and 0 < a <= 30 and p and 0 < p <= 2000):
        continue
    cand[r['code']] = r
print('信義車位候選(9區・面積≤30・價≤2000萬)', len(cand), flush=True)

own = D + 'park_sy_detail.jsonl'
cache = {}
for f_ in [own]:
    if os.path.exists(f_):
        for ln in open(f_, encoding='utf-8'):
            try:
                v = json.loads(ln); cache[v['code']] = v
            except Exception:
                pass
LK = threading.Lock()
fh = open(own, 'a', buffering=1)
H = {'User-Agent': UA, 'Accept-Language': 'zh-TW,zh;q=0.9'}

def fetch(code):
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
                      'qz': cd.get('areaBuilding'),
                      'typ': dd.get('houseType') or dd.get('houseTypeName') or cd.get('houseType') or '',
                      'park': cd.get('parkType') or cd.get('parkKind') or dd.get('parkType') or '',
                      'ok': 1})
        else:
            v['err'] = 'no_next_data'
    except Exception as e:
        v['err'] = str(e)[:60]
    with LK:
        fh.write(json.dumps(v, ensure_ascii=False) + '\n'); cache[code] = v
    return v

todo = [c for c in cand if c not in cache or not cache[c].get('ok')]
print('SY車位 待抓', len(todo), '/', len(cand), flush=True)
with ThreadPoolExecutor(6) as ex:
    list(ex.map(fetch, todo))

out = []
for code, r in cand.items():
    v = cache.get(code) or {}
    if not v.get('lat'):
        continue
    dm, ok = in3k(v['lat'], v['lng'])
    if not ok:
        continue
    try:
        qz = float(str(v.get('qz') or r.get('area')).replace(',', ''))
    except Exception:
        qz = r.get('area')
    tot = v.get('total') or r.get('price')
    try:
        tot = float(str(tot).replace(',', ''))
    except Exception:
        tot = None
    if qz and qz > 30:
        continue
    if tot and tot > 2000:
        continue
    out.append({'code': code, '來源': '信義', '標題': (r.get('title') or '')[:60],
                '車型': v.get('park') or v.get('typ') or '', '坪': qz, '總價萬': tot,
                '單價': str(v.get('uni') or ''), '地址': v.get('addr') or r.get('address') or '',
                'url': 'https://www.sinyi.com.tw/buy/house/%s' % code,
                '距離m': dm, 'lat': v['lat'], 'lng': v['lng']})
json.dump(out, open(D + 'park_sinyi.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('信義車位 3km池%s件' % len(out))
