# 1127A 來源1 591出租：kind2/3×9區 列表→(坪≤12|未標)→詳情pin/真坪→3km×≤10坪套房
import sys, os, json, time, re
sys.path.insert(0, os.path.expanduser('~/Task1127A/scripts'))
from t1127lib import *
dohpatch()
import requests
H = {'User-Agent': UA}
SECT = {'中正區': 1, '大同區': 2, '中山區': 3, '松山區': 4, '大安區': 5, '信義區': 7}
for name in ['內湖區', '士林區', '南港區']:
    for sec in (6, 8, 9, 10, 11, 12, 13):
        if sec in SECT.values():
            continue
        try:
            h = requests.get(f'https://rent.591.com.tw/list?region=1&section={sec}&kind=2&page=1', headers=H, timeout=20).text
            if name in h[:120000] or re.search(name, h):
                SECT[name] = sec
                break
        except Exception:
            pass
        time.sleep(0.3)
print('SECT', SECT, flush=True)

OUT = D + 'rent_list.jsonl'
done = set()
for f_ in (OUT, '/home/kevin/Task5/data/t5a4c/rent3k_list.jsonl'):
    if os.path.exists(f_):
        for ln in open(f_, encoding='utf-8'):
            try:
                done.add(str(json.loads(ln)['id']))
            except Exception:
                pass

def get(url, tries=4):
    for a in range(tries):
        try:
            r = requests.get(url, headers=H, timeout=25)
            if r.status_code == 200 and len(r.text) > 120000:
                return r.text
        except Exception:
            pass
        time.sleep(2 + a * 2)
    return None

f = open(OUT, 'a', encoding='utf-8')
for sec, sid in SECT.items():
    for kind, kname in {2: '獨立套房', 3: '分租套房'}.items():
        page, short = 1, 0
        while True:
            h = get(f'https://rent.591.com.tw/list?region=1&section={sid}&kind={kind}&page={page}')
            if h is None:
                print(sec, kname, 'p', page, 'FAIL', flush=True)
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
                if hid in done:
                    continue
                txt = re.sub(r'<[^>]+>', '|', c[:6000])
                rent = re.search(r'([\d,]{4,10})\s*元/(?:月|坪)', txt)
                pg = re.search(r'([\d.]+)\s*坪', txt)
                addr = re.search(r'(台北市[^|]{2,40}?|' + sec[:3] + r'[^|]{2,38}?)(?:\||$)', txt)
                lay = re.search(r'(\d房\d*廳?\d*衛?)', txt)
                fl = re.search(r'(\d+(?:-\d+)?樓/共?\d+樓|\d+樓共\d+樓|B\d+樓?[^|]{0,8}樓)', txt)
                f.write(json.dumps({'id': hid, 'sec': sec, 'kind': kname,
                                    'rent_txt': rent.group(1).replace(',', '') if rent else None,
                                    'ping': float(pg.group(1)) if pg else None,
                                    'addr_txt': (addr.group(1).strip() if addr else ''),
                                    'layout': lay.group(1) if lay else '', 'floor': fl.group(1) if fl else '',
                                    'page': page}, ensure_ascii=False) + '\n')
                done.add(hid)
            f.flush()
            print(sec, kname, 'p', page, 'cum', len(done), flush=True)
            page += 1
            time.sleep(0.55)
            if page > 120:
                break
f.close()

# 第二步：詳情（種子＝t5a4c pins）
PF = D + 'rent_pins.jsonl'
pdone = {}
for f_ in ('/home/kevin/Task5/data/t5a4c/rent3k_pins.jsonl', PF):
    if os.path.exists(f_):
        for ln in open(f_, encoding='utf-8'):
            try:
                v = json.loads(ln)
                pdone[str(v['id'])] = v
            except Exception:
                pass
rows = []
seen = set()
for ln in open(OUT, encoding='utf-8'):
    r = json.loads(ln)
    if r['id'] in seen:
        continue
    seen.add(r['id'])
    rows.append(r)
todo = [r for r in rows if r['id'] not in pdone and (r.get('ping') is None or r['ping'] <= 12) and r.get('rent_txt')]
print('待抓詳情', len(todo), '已有', len(pdone), flush=True)
fh = open(PF, 'a', encoding='utf-8')
for n, r in enumerate(todo, 1):
    got = None
    for a in range(3):
        try:
            h = requests.get(f'https://rent.591.com.tw/{r["id"]}', headers=H, timeout=20).text
            if len(h) < 60000:
                got = {'dead': 1}
                break
            u = re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1), 16)), h)
            rent = re.search(r'"price":(\d+)', u)
            pg = re.search(r'"([\d.]+)坪"', u)
            shape = re.search(r'"(電梯大樓|住宅大樓|華廈|公寓|透天厝|套房|店面|事務所|其他)"', u)
            kind2 = re.search(r'(整層住家|獨立套房|分租套房|分套房|分層式|整棟|雅房)', u)
            pin = re.search(r'"([\u4e00-\u9fff][^"]{2,30})",\s*"(2[2-5]\.[0-9]{4,})",\s*"(12[0-9]\.[0-9]{4,})",\s*"(?:距房屋約)?', u)
            got = {'rent': int(rent.group(1)) if rent else None,
                   'ping': float(pg.group(1)) if pg else r.get('ping'),
                   'shape': shape.group(1) if shape else '', 'kind2': kind2.group(1) if kind2 else '',
                   'addr': pin.group(1) if pin else '',
                   'lat': float(pin.group(2)) if pin else None, 'lng': float(pin.group(3)) if pin else None}
            break
        except Exception:
            time.sleep(2 + a)
    rec = dict(r)
    rec.update(got or {'err': 1})
    fh.write(json.dumps(rec, ensure_ascii=False) + '\n')
    pdone[r['id']] = rec
    if n % 40 == 0:
        print('pin', n, '/', len(todo), flush=True)
    time.sleep(0.35)
fh.close()

# 彙整：套房 kinds、≤10坪、3km
out, nopin = [], []
for v in pdone.values():
    if v.get('dead') or v.get('err'):
        continue
    rent = v.get('rent') or (int(v['rent_txt']) if v.get('rent_txt') else None)
    pg = v.get('ping')
    if not rent or (pg and pg > 10):
        continue
    lat, lng = v.get('lat'), v.get('lng')
    if not lat:
        nopin.append({'id': v['id'], '地址': v.get('addr') or v.get('addr_txt'), '月租': rent, '坪': pg,
                      '定位': '無pin', 'url': f"https://rent.591.com.tw/{v['id']}"})
        continue
    dm, ok = in3k(lat, lng)
    if not ok:
        continue
    out.append({'id': v['id'], '來源': '591', '型態': v.get('kind2') or v.get('kind'), '月租': rent, '坪': pg,
                '每坪': round(rent / pg) if pg else None, '樓層': v.get('floor', ''), '地址': v.get('addr') or v.get('addr_txt'),
                '格局': v.get('layout', ''), '距離m': dm, 'url': f"https://rent.591.com.tw/{v['id']}"})
out.sort(key=lambda x: (x['距離m'] or 9e9))
save_json(out, D + 'rent_591.json')
save_json(nopin, D + 'rent_591_nopin.json')
print('591 套房≤10坪 3km內:', len(out), '無pin:', len(nopin))
