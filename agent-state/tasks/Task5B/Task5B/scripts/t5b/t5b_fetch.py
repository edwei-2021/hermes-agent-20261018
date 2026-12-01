# 任務5B 步驟3：詳情抓取（BFF 單請求/件；權狀正典=ware.area；含坐標/電梯key/土地持分）
import json, os, re, sys, time, requests

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/'}
OUT = os.path.expanduser('~/Task5B/data/t5b')
SHARD, NSHARD = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 1)
cand = [c for c in json.load(open(OUT + '/cand5b.json')) if c['id'] % NSHARD == SHARD]
CF = OUT + f'/det_5b_{SHARD}.jsonl'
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
        for sec in inf.values():
            if not isinstance(sec, dict): continue
            for k, item in sec.items():
                if 'elevator' in k.lower() or '電梯' in k:
                    val = (item or {}).get('value') if isinstance(item, dict) else item
                    if val: v['elev_bff'] = str(val)
        try:
            a = float(w.get('area') or 0)
            if 1 < a < 300:
                v['qz'] = a
        except Exception: pass
        try:
            ga = float(w.get('groundarea') or 0)
            if 0 < ga < 500: v['td'] = ga
            else: v['td_missing'] = True
        except Exception:
            v['td_missing'] = True
        if w.get('ground_area_type'):
            v['gatype'] = str(w.get('ground_area_type'))
        try:
            la, ln_ = float(loc.get('lat') or 0), float(loc.get('lng') or 0)
            if 24 < la < 26.5 and 119 < ln_ < 122.5:
                v['lat'], v['lng'] = la, ln_
        except Exception:
            pass
        v['state'] = w.get('state')
        wp = w.get('price')
        if wp:
            try: v['price_detail'] = float(wp)
            except Exception: pass
        pd_ = j.get('post_days')
        if pd_ is not None:
            try: v['post_days'] = int(pd_)
            except Exception: pass
        if j.get('status') not in (None, 1, '1'):
            v['bff_status'] = j.get('status')
        v['ok'] = True
    except Exception as e:
        v['err_bff'] = str(e)[:80]
    return v

todo = [c for c in cand if c['id'] not in done]
print(f'[5b] cand {len(cand)} done {len(done)} todo {len(todo)}', flush=True)
nfail = 0; consec = 0; slp = 0.35
for i, c in enumerate(todo, 1):
    v = fetch(c['id'])
    f.write(json.dumps(v, ensure_ascii=False) + '\n')
    if not v.get('ok'):
        nfail += 1; consec += 1
        if consec >= 3:
            print(f'  throttle? sleep 8s (consec={consec})', flush=True)
            time.sleep(8); consec = 0; slp = min(slp * 2, 3.0)
    else:
        consec = 0
    if i % 200 == 0:
        print(f'{i}/{len(todo)} fail={nfail} slp={slp}', flush=True)
    time.sleep(slp)
f.close()
print('FETCH SHARD DONE', flush=True)
