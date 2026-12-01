# 任務5A v6 覆核 v2：改用 591 BFF detail API（SSR 頁為 SPA、HTML 無資料；BFF 才有 ware/remark/CarPlace/status）
import json, os, re, time, requests
B = os.path.expanduser('~/Task5/data/t5a1120')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36',
     'Referer': 'https://sale.591.com.tw/'}
cands = json.load(open(B + '/audit4.json'))
done = set()
fp = B + '/smallaudit2.jsonl'
if os.path.exists(fp):
    for ln in open(fp, encoding='utf-8'):
        try:
            r = json.loads(ln)
            if r.get('ok'):
                done.add(r['id'])
        except Exception:
            pass
NS = int(os.environ.get('A4NSHARD', '1')); SH = int(os.environ.get('A4SHARD', '0'))
f = open(fp, 'a', encoding='utf-8', buffering=1)
todo = [x for x in cands if x['id'] not in done and x['id'] % NS == SH]
print('待覆核', len(todo), flush=True)
for i, x in enumerate(todo, 1):
    hid = x['id']
    v = {'id': hid, 'ok': False}
    try:
        j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail', params={'id': hid}, headers=H, timeout=25).json()
        w = j.get('ware') or {}
        inf = j.get('info') or {}
        sec3 = inf.get('3') or {}
        g = lambda k: ((sec3.get(k) or {}).get('value') if isinstance(sec3.get(k), dict) else None) or ''
        v['status'] = j.get('status')
        v['endDays'] = j.get('endDays')
        v['title'] = (j.get('title') or '').strip()
        v['waddr'] = w.get('address') or ''
        v['price'] = w.get('price')
        v['area'] = w.get('area')
        v['room'] = w.get('room')
        v['hall'] = w.get('hall')
        v['toilet'] = w.get('toilet')
        v['floor'] = f"{w.get('floor')}/{w.get('allfloor')}"
        v['carplace'] = str(g('CarPlace'))
        v['shape'] = str(g('Shape'))
        v['isrent'] = str(g('IsRenting'))
        v['manage'] = str(g('ManagePrice'))
        rm = j.get('remark') or ''
        if isinstance(rm, dict):
            rm = json.dumps(rm, ensure_ascii=False)
        v['remark'] = re.sub(r'<[^>]+>', ' ', str(rm))[:900]
        v['ok'] = True
    except Exception as e:
        v['err'] = str(e)[:80]
    f.write(json.dumps(v, ensure_ascii=False) + '\n')
    if i % 20 == 0:
        print(f'{i}/{len(todo)}', flush=True)
    time.sleep(0.5)
print('AUDIT2B DONE', flush=True)
