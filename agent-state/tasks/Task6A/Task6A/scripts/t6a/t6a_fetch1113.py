# 任務6A 步驟3：出售候補 BFF 詳情抓取（坐標/權狀/土地持分/現況在售確認）
import json, os, re, sys, time, requests

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/'}
D = os.path.expanduser('~/Task6A/data/t6a')
cand = json.load(open(D + '/cands_sale_1113.json'))
CF = D + '/det_sale_6a.jsonl'
done = {}
if os.path.exists(CF):
    for ln in open(CF, encoding='utf-8'):
        try:
            r = json.loads(ln)
            if r.get('ok'): done[r['id']] = r
        except Exception: pass

f = open(CF, 'a', buffering=1)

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
        v['purpose'] = g('3', 'Purpose') or ''
        v['is_renting'] = g('3', 'IsRenting') or ''
        for sec in inf.values():
            if not isinstance(sec, dict): continue
            for k, item in sec.items():
                if 'elevator' in k.lower() or '電梯' in k:
                    val = (item or {}).get('value') if isinstance(item, dict) else item
                    if val: v['elev_bff'] = str(val)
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
        v['state'] = w.get('state')
        if w.get('price'):
            try: v['price_detail'] = float(w.get('price'))
            except Exception: pass
        if j.get('status') not in (None, 1, '1'):
            v['bff_status'] = j.get('status')
        v['ok'] = True
    except Exception as e:
        v['err_bff'] = str(e)[:80]
    return v

todo = [c for c in cand if c['id'] not in done]
print(f'[6a-sale] cand {len(cand)} done {len(done)} todo {len(todo)}', flush=True)
nfail = 0; consec = 0; slp = 0.4
for i, c in enumerate(todo, 1):
    v = fetch(c['id'])
    f.write(json.dumps(v, ensure_ascii=False) + '\n')
    if not v.get('ok'):
        nfail += 1; consec += 1
        if consec >= 3:
            print(f'  throttle? sleep 10s', flush=True)
            time.sleep(10); consec = 0; slp = min(slp * 2, 3.0)
    else:
        consec = 0
    if i % 150 == 0:
        print(f'{i}/{len(todo)} fail={nfail} slp={slp}', flush=True)
    time.sleep(slp)
f.close()
print('T6A_FETCH_SALE_DONE', flush=True)
