# 1127A 車位出租來源1（Ed 12-02）：591 車位出租 rent.591 SSR kind=8 ×9區 → 卡片解析 → 詳情pin座標（池快取）→ 3km
import sys, os, json, time, re
sys.path.insert(0, os.path.expanduser('~/Task1127A/scripts'))
from t1127lib import *
dohpatch()
import requests
H = {'User-Agent': UA, 'Accept-Language': 'zh-TW,zh;q=0.9'}
SECT = {'中正區': 1, '大同區': 2, '中山區': 3, '松山區': 4, '大安區': 5, '信義區': 7,
        '士林區': 8, '內湖區': 10, '南港區': 11}

items = {}
for name, sid in SECT.items():
    page, short = 1, 0
    while page <= 60:
        h = None
        for a in range(3):
            try:
                r = requests.get(f'https://rent.591.com.tw/list?region=1&section={sid}&kind=8&page={page}',
                                 headers=H, timeout=25)
                if r.status_code == 200 and len(r.text) > 60000:
                    h = r.text
                    break
            except Exception:
                pass
            time.sleep(2 + a * 3)
        if h is None:
            print(name, 'p', page, 'FAIL', flush=True)
            break
        chunks = h.split('<div class="item" data-id="')[1:]
        if len(chunks) < 5:
            short += 1
            if short >= 2:
                break
            page += 1
            continue
        short = 0
        for c in chunks:
            mid = re.match(r'(\d{6,8})', c)
            if not mid:
                continue
            hid = mid.group(1)
            if hid in items:
                continue
            txt = re.sub(r'\|+', '|', re.sub(r'<[^>]+>', '|', c[:5000]))
            rent = re.search(r'([\d,]{3,9})\|?元/月', txt)
            pg = re.search(r'([\d.]+)\|?坪', txt)
            tag = '機械式' if '機械式' in txt else ('平面式' if '平面式' in txt else '')
            if '車位' not in txt and not tag:
                continue
            ttl = re.search(r'\|([^|]{6,70})', txt)
            addr = re.search(r'(中正區|大同區|中山區|松山區|大安區|信義區|士林區|內湖區|南港區)[-—]([^|]{2,42})', txt)
            items[hid] = {'id': hid, 'sec': name, 'title': (ttl.group(1) if ttl else '')[:60],
                          'tag': tag, 'ping': float(pg.group(1)) if pg else None,
                          'rent': int(rent.group(1).replace(',', '')) if rent else None,
                          'addr': ((addr.group(1) + addr.group(2)).strip() if addr else name)}
        print('車位出租', name, 'p', page, '累計', len(items), flush=True)
        page += 1
        time.sleep(0.7)
    time.sleep(0.8)

POOL = D + 'park_591rent_pool.jsonl'
pool = {}
if os.path.exists(POOL):
    for ln in open(POOL, encoding='utf-8'):
        try:
            v = json.loads(ln); pool[v['id']] = v
        except Exception:
            pass
def _in3k(v):
    if not v.get('lat'):
        return False
    dm, ok = in3k(v['lat'], v['lng'])
    return ok
todo = [h for h in items.values()
        if h['id'] not in pool or not pool[h['id']].get('lat') or
        (pool[h['id']].get('lat') and _in3k(pool[h['id']]) and
         ('ptype' not in pool[h['id']] or (not h['rent'] and 'price' not in pool[h['id']])))]
print('待抓pin', len(todo), '/', len(items), flush=True)
fh = open(POOL, 'a', buffering=1)
for n, r in enumerate(todo, 1):
    got = {}
    for a in range(3):
        try:
            h = requests.get(f'https://rent.591.com.tw/{r["id"]}', headers=H, timeout=20).text
            if len(h) < 40000:
                got = {'dead': 1}
                break
            u = re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1), 16)), h)
            pin = re.search(r'"([\u4e00-\u9fff][^"]{2,30})",\s*"(2[2-5]\.[0-9]{4,})",\s*"(12[0-9]\.[0-9]{4,})"', u)
            got = {'lat': float(pin.group(2)) if pin else None,
                   'lng': float(pin.group(3)) if pin else None,
                   'paddr': pin.group(1) if pin else ''}
            mp = re.search(r'"price"\s*:\s*"?(\d{3,7})"?', u)
            if mp:
                got['price'] = int(mp.group(1))
            mt = re.search(r'車位類型[^一-龥]{0,8}([一-龥]{2,12})', u)
            if mt:
                got['ptype'] = mt.group(1)
            break
        except Exception:
            time.sleep(2 + a)
    rec = {'id': r['id'], 'rt': time.strftime('%Y-%m-%d')}
    rec.update(got or {'err': 1})
    pool[r['id']] = rec
    fh.write(json.dumps(rec, ensure_ascii=False) + '\n')
    if n % 25 == 0:
        print('pin %s/%s' % (n, len(todo)), flush=True)
    time.sleep(0.5)
fh.close()

out = []
for r in items.values():
    v = pool.get(r['id']) or {}
    if not v.get('lat'):
        continue
    dm, ok = in3k(v['lat'], v['lng'])
    if not ok:
        continue
    txt = (r['title'] or '') + ' ' + (r['tag'] or '') + ' ' + (v.get('ptype') or '')
    rent = r['rent'] or v.get('price')
    out.append({'id': r['id'], '來源': '591', '標題': r['title'], '形態標': r['tag'] or (v.get('ptype') or ''),
                '分類': park_class(txt), '坪': r['ping'], '月租': rent,
                '每坪': round(rent / r['ping']) if (rent and r['ping']) else None,
                '地址': v.get('paddr') or r['addr'],
                'url': f'https://rent.591.com.tw/{r["id"]}', '距離m': dm,
                'lat': v['lat'], 'lng': v['lng']})
out.sort(key=lambda x: x['距離m'] or 9e9)
save_json(out, D + 'park_591_rent.json')
print('591車位出租 掛牌%s 3km池%s' % (len(items), len(out)))
