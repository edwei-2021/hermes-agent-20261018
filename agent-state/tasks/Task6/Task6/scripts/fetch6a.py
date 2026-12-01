# 任務6A：494 件 4F/4F 公寓詳情抓取（BFF sale/detail；權狀坪=ware.area、座標=location、地址=info.2.zAddress）
import json, os, re, time, random, requests

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/'}
OUT = os.path.expanduser('~/Task6/data/6a')
cand = json.load(open(OUT + '/cand4.json'))
CF = OUT + '/det6a.jsonl'
done = set()
if os.path.exists(CF):
    for ln in open(CF, encoding='utf-8'):
        try:
            r = json.loads(ln)
            if r.get('ok') and 'desc' in r:
                done.add(r['id'])
        except Exception:
            pass

f = open(CF, 'a', buffering=1)

def fetch(hid):
    v = {'id': hid, 'ok': False, 'desc': ''}
    try:
        j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail',
                         params={'id': hid}, headers=H, timeout=25).json()
        inf = j.get('info') or {}
        loc = j.get('location') or {}
        w = j.get('ware') or {}
        g = lambda sec, key: ((inf.get(sec) or {}).get(key) or {}).get('value')
        v['shape'] = (g('3', 'Shape') or '').strip()
        v['floor'] = g('2', 'Floor') or ''
        v['age'] = g('1', 'HouseAge') or ''
        v['addr'] = g('2', 'zAddress') or ''
        v['community'] = re.sub(r'<[^>]+>', '', g('2', 'Community') or '')
        v['purpose'] = g('3', 'Purpose') or ''
        v['is_renting'] = g('3', 'IsRenting') or ''
        try:
            a = float(w.get('area') or 0)
            if 1 < a < 300:
                v['qz'] = a
        except Exception:
            pass
        try:
            la, ln_ = float(loc.get('lat') or 0), float(loc.get('lng') or 0)
            if 25.0 < la < 25.3 and 121.4 < ln_ < 121.75:
                v['lat'], v['lng'] = la, ln_
        except Exception:
            pass
        v['state'] = w.get('state')
        rw = j.get('remark')
        if isinstance(rw, dict):
            rw = str(rw.get('content') or rw.get('value') or '')
        if rw:
            v['desc'] = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', str(rw)))[:2500]
        d_ = j.get('description')
        if isinstance(d_, dict):
            v['desc_meta'] = str(d_.get('content') or d_.get('value') or '')[:1200]
        elif d_ is not None:
            v['desc_meta'] = str(d_)[:1200]
        else:
            v['desc_meta'] = ''
        try:
            v['wfloor'] = int(w.get('floor') or 0)
            v['wallfloor'] = int(w.get('allfloor') or 0)
        except Exception:
            pass
        wp = w.get('price')
        if wp:
            try:
                v['price_detail'] = float(wp)
            except Exception:
                pass
        v['ok'] = True
    except Exception as e:
        v['err_bff'] = str(e)[:80]
    return v

n = 0
for c in cand:
    hid = c['houseid']
    if hid in done:
        continue
    v = fetch(hid)
    v['title'] = c.get('title') or ''
    v['price'] = c.get('price')
    v['unitprice'] = c.get('unitprice')
    v['address'] = c.get('address') or ''
    v['region'] = c.get('region_name') or ''
    f.write(json.dumps(v, ensure_ascii=False) + '\n')
    n += 1
    if n % 25 == 0:
        print(f'FETCH6A_PROGRESS {n}', flush=True)
    time.sleep(0.9 + random.random() * 0.6)
print('FETCH6A_DONE', n, 'total_done', len(done) + n, flush=True)
