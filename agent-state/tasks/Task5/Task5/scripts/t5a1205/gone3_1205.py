# 補抓：1120報告中「仍在售但1205列表漏抓」129件（BFF 詳情＋RatioRate 直接公設比）
import json, os, re, sys, time, requests
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/'}
OUT = os.path.expanduser('~/Task5/data/t5a1205')
ids = [str(i) for i in json.load(open(OUT + '/rep_gone_ids_591.json'))]
gs = {}
import glob
for fp in glob.glob(OUT + '/gone_state_*.jsonl'):
    for ln in open(fp, encoding='utf-8'):
        r = json.loads(ln)
        gs[str(r['id'])] = r.get('state')
live = [i for i in ids if str(gs.get(i)) == '2']
CF = OUT + '/det_1205_3.jsonl'
done = set()
for fp in glob.glob(OUT + '/det_1205_3.jsonl'):
    for ln in open(fp, encoding='utf-8'):
        try:
            done.add(json.loads(ln)['id'])
        except Exception:
            pass
todo = [i for i in live if int(i) not in done]
print('live', len(live), 'todo', len(todo), flush=True)
f = open(CF, 'a', buffering=1)
for n, hid in enumerate(todo, 1):
    v = {'id': int(hid), 'ok': False}
    try:
        j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail', params={'id': hid}, headers=H, timeout=25).json()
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
        v['room_bff'] = g('3', 'RoomNum') or ''
        for sec in inf.values():
            if isinstance(sec, dict):
                rr = (sec.get('RatioRate') or {})
                if isinstance(rr, dict) and rr.get('value'):
                    v['rr'] = str(rr['value']).strip()
                for k, item in sec.items():
                    if 'elevator' in k.lower():
                        val = (item or {}).get('value') if isinstance(item, dict) else item
                        if val:
                            v['elev_bff'] = str(val)
        try:
            a = float(w.get('area') or 0)
            if 1 < a < 300:
                v['qz'] = a
        except Exception:
            pass
        try:
            p = float(w.get('price') or 0)
            if p > 10:
                v['price_detail'] = p
        except Exception:
            pass
        try:
            la, ln_ = float(loc.get('lat') or 0), float(loc.get('lng') or 0)
            if 24 < la < 26.5 and 119 < ln_ < 122.5:
                v['lat'], v['lng'] = la, ln_
        except Exception:
            pass
        v['ok'] = True
    except Exception as e:
        v['err'] = str(e)[:80]
    f.write(json.dumps(v, ensure_ascii=False) + '\n')
    if n % 25 == 0:
        print(f'{n}/{len(todo)}', flush=True)
    time.sleep(0.35)
print('GONE3_DONE', flush=True)
