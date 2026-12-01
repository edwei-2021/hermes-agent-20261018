# 限流後補抓缺件（多輪退避）
import json, os, time
import requests
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/'}
D = os.path.expanduser('~/Task6A/data/t6a')
CF = D + '/det_sale_6a.jsonl'

def fetch(hid):
    v = {'id': hid, 'ok': False}
    try:
        j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail',
                         params={'id': hid}, headers=H, timeout=25).json()
        data = j.get('data') or j
        inf = data.get('info') or {}
        loc = data.get('location') or {}
        w = data.get('ware') or {}
        if not w and not inf:
            v['err_bff'] = 'data=null(限流?)'
            return v
        g = lambda sec, key: ((inf.get(sec) or {}).get(key) or {}).get('value')
        v['shape'] = (g('3', 'Shape') or '').strip()
        v['floor'] = g('2', 'Floor') or ''
        v['age'] = g('1', 'HouseAge') or ''
        v['addr'] = g('2', 'zAddress') or ''
        v['layout'] = g('3', 'Room') or g('2', 'Room') or ''
        try:
            a = float(w.get('area') or 0)
            if 1 < a < 300: v['qz'] = a
        except Exception: pass
        try:
            ga = float(w.get('groundarea') or 0)
            if 0 < ga < 500: v['td'] = ga
        except Exception: pass
        try:
            la, ln_ = float(loc.get('lat') or 0), float(loc.get('lng') or 0)
            if 24 < la < 26.5 and 119 < ln_ < 122.5:
                v['lat'], v['lng'] = la, ln_
        except Exception: pass
        if w.get('price'):
            try: v['price_detail'] = float(w.get('price'))
            except Exception: pass
        v['ok'] = True
    except Exception as e:
        v['err_bff'] = str(e)[:80]
    return v

cand = [str(c['id']) for c in json.load(open(D + '/cands_sale.json'))]
for rnd in range(4):
    done = set()
    for ln in open(CF, encoding='utf-8'):
        try:
            r = json.loads(ln)
            if r.get('ok'): done.add(str(r['id']))
        except Exception: pass
    missing = [i for i in cand if i not in done]
    print(f'round{rnd+1} missing={len(missing)}', flush=True)
    if not missing: break
    f = open(CF, 'a', buffering=1)
    for i in missing:
        v = fetch(i)
        f.write(json.dumps(v, ensure_ascii=False) + '\n')
        time.sleep(3 if v.get('ok') else 9)
    f.close()
print('RETRY_DONE', flush=True)
