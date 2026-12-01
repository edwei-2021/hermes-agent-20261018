# 1127A 來源1 591待售：9行政區全量列表→公寓且坪數≥14(寬篩)→詳情pin→3km→hid_area權狀坪正典≥15
import sys, os, json, time, re
sys.path.insert(0, os.path.expanduser('~/Task1127A/scripts'))
from t1127lib import *
dohpatch()
import requests
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/', 'Accept': 'application/json'}
L = 'https://bff-house.591.com.tw/v1/web/sale/list'
DT = 'https://bff-house.591.com.tw/v1/web/sale/detail'
SECT = {'中正區': 1, '大同區': 2, '中山區': 3, '松山區': 4, '大安區': 5, '信義區': 7}
# 補齊剩下3區 section id（用列表首筆 town 反查）
for name in ['內湖區', '士林區', '南港區']:
    if name in SECT:
        continue
    for sec in (6, 8, 9, 10, 11, 12, 13):
        if sec in SECT.values():
            continue
        try:
            j = requests.get(L, params={'type': 2, 'category': 1, 'regionid': 1, 'section': sec,
                                        'firstRow': 0, 'shType': 'list', 'sort': 1}, headers=H, timeout=20).json()
            hl = (j.get('data') or {}).get('house_list') or []
            if hl and N(hl[0].get('town')) == name:
                SECT[name] = sec
                break
        except Exception:
            pass
        time.sleep(0.3)
print('SECT', SECT, flush=True)

import threading
from concurrent.futures import ThreadPoolExecutor as TPE
items = {}
def scan_district(name, sec):
    loc = {}
    off = 0
    while off < 6300:
        offs = list(range(off, off + 300, 30))
        def one(o):
            for a in range(4):
                try:
                    r = requests.get(L, params={'type': 2, 'category': 1, 'regionid': 1, 'section': sec,
                                                'firstRow': o, 'shType': 'list', 'sort': 1}, headers=H, timeout=25).json()
                    return (r.get('data') or {}).get('house_list') or []
                except Exception:
                    time.sleep(1 + a)
            return None
        res = list(TPE(10).map(one, offs))
        bad = [offs[k] for k, hl in enumerate(res) if hl is None]
        if bad:
            res2 = list(TPE(4).map(one, bad))
            for k, o in enumerate(bad):
                res[offs.index(o)] = res2[k] or []
        got = 0
        for hl in res:
            for it in (hl or []):
                it['_sect'] = name
                loc[str(it['houseid'])] = it
            got += len(hl or [])
        print(name, off, '+', got, 'cum', len(loc), flush=True)
        if got < 300:
            break
        off += 300
    return loc
import os
LC = '/home/kevin/Task1127A/data/list591_cache.json'
if os.path.exists(LC) and time.time() - os.path.getmtime(LC) < 10800:
    items = json.load(open(LC))
    print('列表用快取', len(items), flush=True)
else:
    with TPE(9) as ex:
        for d in ex.map(lambda kv: scan_district(*kv), SECT.items()):
            items.update(d)
    json.dump(items, open(LC, 'w'), ensure_ascii=False)
print('列表全量', len(items), flush=True)

cand = {}
for hid, it in items.items():
    if it.get('shape_name') != '公寓':
        continue
    pg = parse_ping(it.get('area') or it.get('info_ping') or it.get('ping'))
    if pg is not None and pg < 14:
        continue
    cand[hid] = it
print('公寓≥14(寬) 候選', len(cand), flush=True)

# pin 快取種子
pins = {}
for f, k in (('/home/kevin/Task5/data/t5a4/pin_cache.json', None),):
    if os.path.exists(f):
        pins.update(json.load(open(f)))
pf = D + 'pin_591.jsonl'
if os.path.exists(pf):
    for ln in open(pf, encoding='utf-8'):
        v = json.loads(ln); pins[v['id']] = [v['lat'], v['lng']]
pfh = open(pf, 'a', buffering=1)
det = {}
df = D + 'det_591.jsonl'
dcache = {}
if os.path.exists(df):
    for ln in open(df, encoding='utf-8'):
        v = json.loads(ln); dcache[v['id']] = v
dfh = open(df, 'a', buffering=1)
import threading
from concurrent.futures import ThreadPoolExecutor
LK = threading.Lock()
def fetch_det(hid):
    d = {'id': hid}
    for a in range(4):
        try:
            r = requests.get(DT, params={'id': hid}, headers=H, timeout=25)
            j = r.json()
            break
        except Exception:
            if a == 3:
                d['err'] = 'detail fail'
                return d
            time.sleep(1.0 + a)
    try:
        ware = j.get('ware') or {}
        loc = j.get('location') or {}
        la, ln_ = loc.get('lat'), loc.get('lng')
        d.update({'addr': '', 'lat': float(la) if la else None, 'lng': float(ln_) if ln_ else None,
                  'floor': (str(ware.get('floor')) + 'F/' + str(ware.get('allfloor')) + 'F') if ware.get('floor') is not None else '',
                  'age': ware.get('houseage'), 'qz': ware.get('area') or None,
                  'state': j.get('status'), 'qztry': 1})
    except Exception as e:
        d['err'] = str(e)[:60]
    with LK:
        if d.get('lat') and d.get('lng'):
            pins[hid] = [d['lat'], d['lng']]
            pfh.write(json.dumps({'id': hid, 'lat': d['lat'], 'lng': d['lng']}) + '\n')
        dfh.write(json.dumps(d, ensure_ascii=False) + '\n'); dcache[hid] = d
    return d
todo = [hid for hid in cand if 'qztry' not in (dcache.get(hid) or {})]
print('591 sale det 待抓', len(todo), '/', len(cand), flush=True)
_ctr = [0]
def run_one(hid):
    fetch_det(hid); _ctr[0] += 1
    if _ctr[0] % 200 == 0:
        print('det', _ctr[0], '/', len(todo), flush=True)
with ThreadPoolExecutor(3) as ex:
    list(ex.map(run_one, todo))

# hid_area 權狀坪正典（SSR 詳情頁，僅range內者）
out, nopin = [], []
nf = D + 'nopin_591_sale.jsonl'
nfh = open(nf, 'a', buffering=1)
qzcache = {}
qf = D + 'qz_591.jsonl'
if os.path.exists(qf):
    for ln in open(qf, encoding='utf-8'):
        v = json.loads(ln); qzcache[v['id']] = v.get('qz')
qfh = open(qf, 'a', buffering=1)
for hid, it in cand.items():
    d = dcache.get(hid) or {}
    p = pins.get(hid) or ([d.get('lat'), d.get('lng')] if d.get('lat') else None)
    if not p:
        addr = d.get('addr') or it.get('address')
        rec = {'id': hid, '地址': addr, '標題': it.get('title'), 'ts': time.strftime('%F')}
        g = geo(addr) if addr else None
        if g:
            dm, ok = in3k(g[0], g[1])
            rec.update({'lat': g[0], 'lng': g[1], '定位': g[2], 'dist': dm, 'in3k': ok})
            if ok:
                rec['from'] = 'geo'
                out.append({'id': hid, '來源': '591Ⓟ', '地址': addr, '距離m': dm, '總價萬': it.get('price'),
                            '列表坪': parse_ping(it.get('area') or it.get('info_ping') or it.get('ping')),
                            '權狀坪': (lambda q: q if isinstance(q, (int, float)) and q > 0 else None)(qzcache.get(hid)),
                            '列表單價': it.get('unitprice'),
                            '樓層': d.get('floor') or it.get('floor'), '屋齡': d.get('age'),
                            '標題': it.get('title'), 'url': f'https://sale.591.com.tw/home/house/detail/2/{hid}.html'})
                continue
        nfh.write(json.dumps(rec, ensure_ascii=False) + '\n')
        nopin.append(rec)
        continue
    dm, ok = in3k(p[0], p[1])
    if not ok:
        continue
    qz = d.get('qz')
    if not (isinstance(qz, (int, float)) and qz > 0):
        qz = qzcache.get(hid)
    if not (isinstance(qz, (int, float)) and qz > 0):
        try:
            j = requests.get(DT, params={'id': hid}, headers=H, timeout=25).json()
            dd = (j.get('data') or {}) if j.get('status') == 1 else {}
            qz = dd.get('building_area') or dd.get('area') or -1
            if isinstance(qz, dict):
                qz = qz.get('building') or -1
            qz = float(qz)
        except Exception:
            qz = -1
        qzcache[hid] = qz
        qfh.write(json.dumps({'id': hid, 'qz': qz}, ensure_ascii=False) + '\n')
        time.sleep(0.25)
    pg = qz if isinstance(qz, (int, float)) and qz > 0 else parse_ping(it.get('area') or it.get('info_ping') or it.get('ping'))
    if pg is not None and pg < 15:
        continue
    out.append({'id': hid, '來源': '591', '地址': d.get('addr') or it.get('address'), '距離m': dm,
                '總價萬': it.get('price'), '列表坪': parse_ping(it.get('area') or it.get('info_ping') or it.get('ping')),
                '列表單價': it.get('unitprice'),
                '權狀坪': qz if isinstance(qz, (int, float)) and qz > 0 else None, '樓層': d.get('floor') or it.get('floor'),
                '屋齡': d.get('age'), '標題': it.get('title'),
                'url': f'https://sale.591.com.tw/home/house/detail/2/{hid}.html'})
out.sort(key=lambda x: (x['距離m'] or 9e9))
save_json(out, D + 'sale_591.json')
print('591 公寓≥15 3km內:', len(out), '無pin:', len(nopin))
