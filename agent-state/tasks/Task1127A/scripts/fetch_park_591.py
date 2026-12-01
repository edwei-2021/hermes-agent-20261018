# 1127A 車位來源1（Ed 12-01 新增）：591車位(kind=8)銷售，9行政區列表→池增量→SSR座標→3km池（報告層濾1km）
import sys, os, json, time, re
sys.path.insert(0, os.path.expanduser('~/Task1127A/scripts'))
from t1127lib import *
dohpatch()
import requests
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/', 'Accept': 'application/json'}
L = 'https://bff-house.591.com.tw/v1/web/sale/list'
SECT = {'中正區': 1, '大同區': 2, '中山區': 3, '松山區': 4, '大安區': 5, '信義區': 7,
        '士林區': 8, '內湖區': 10, '南港區': 11}  # 12-01 以 section_name 實測固化（車位列表 town=None 勿再探測）

items = {}
for name, sec in SECT.items():
    off, tot = 0, None
    while tot is None or off < min(tot, 1500):
        j = None
        for a in range(4):
            try:
                j = requests.get(L, params={'type': 2, 'kind': 8, 'regionid': 1, 'section': sec,
                                            'firstRow': off, 'shType': 'list'}, headers=H, timeout=25).json()
                if (j.get('data') or {}).get('house_list') is not None:
                    break
            except Exception:
                pass
            time.sleep(3 + a * 5)
        d = (j or {}).get('data') or {}
        hl = d.get('house_list') or []
        if isinstance(d.get('total'), int):
            tot = d['total']
        for it in hl:
            if it.get('kind') == 8 and it.get('houseid'):
                items[str(it['houseid'])] = it
        if not hl:
            break
        off += 30
        time.sleep(1.2)
    time.sleep(0.8)
    print('車位列表', name, '累計', len(items), flush=True)

# 池增量（座標快取）
POOL = D + 'park_591_pool.jsonl'
pool = {}
if os.path.exists(POOL):
    for ln in open(POOL, encoding='utf-8'):
        try:
            v = json.loads(ln); pool[v['id']] = v
        except Exception:
            pass
todo = [h for h, it in items.items()
        if h not in pool or (not pool[h].get('lat') and str(pool[h].get('rt')) != str(it.get('refreshtime')))]
print('待抓座標', len(todo), '/', len(items), flush=True)
fh = open(POOL, 'a', buffering=1)
for n, hid in enumerate(todo, 1):
    p = None
    for a in range(2):
        try:
            h = requests.get('https://sale.591.com.tw/home/house/detail/2/%s.html' % hid,
                             headers={'User-Agent': UA}, timeout=25).text
            la = re.search(r'"latitude":\s*"?([\d.]+)', h)
            ln = re.search(r'"longitude":\s*"?([\d.]+)', h)
            if la and ln:
                p = [float(la.group(1)), float(ln.group(1))]
            break
        except Exception:
            time.sleep(4)
    rec = {'id': hid, 'rt': items[hid].get('refreshtime'), 'lat': p[0] if p else None,
           'lng': p[1] if p else None, 'date': time.strftime('%Y-%m-%d')}
    pool[hid] = rec
    fh.write(json.dumps(rec, ensure_ascii=False) + '\n')
    if n % 10 == 0:
        print('座標 %s/%s' % (n, len(todo)), flush=True)
    time.sleep(2.2)

out = []
for hid, it in items.items():
    rec = pool.get(hid) or {}
    if not rec.get('lat'):
        continue
    dm, ok = in3k(rec['lat'], rec['lng'])
    if not ok:
        continue
    try:
        pg = float(it.get('area')) or None
    except Exception:
        pg = None
    cart = '·'.join(x for x in (it.get('carttype'), it.get('cartmodel')) if x)
    out.append({'id': hid, '來源': '591', '標題': (it.get('title') or '')[:60], '車型': cart,
                '坪': pg, '總價萬': it.get('price') or None, '單價': it.get('unitprice') or '',
                '地址': it.get('address') or it.get('street_name') or (it.get('section_name') or ''),
                'url': 'https://sale.591.com.tw/home/house/detail/2/%s.html' % hid,
                '距離m': dm, 'lat': rec['lat'], 'lng': rec['lng']})
json.dump(out, open(D + 'park_591.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('591車位 掛牌%s件 3km池%s件' % (len(items), len(out)))
