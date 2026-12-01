# 任務5A 步驟4.7：格局稽核（Ed 11-10：公寓至少2房，套房=1房排除）
# 抓 BFF info.1.Layout + ware.room_num，輸出 layout.jsonl {'id','ok','layout','room','hall'}
import json, os, re, time, requests

B = os.path.expanduser('~/Task5/data/t5a1120')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36',
     'Referer': 'https://sale.591.com.tw/'}
items = json.load(open(B + '/final.json'))
done = set()
fp = B + '/layout.jsonl'
if os.path.exists(fp):
    for ln in open(fp, encoding='utf-8'):
        try:
            done.add(json.loads(ln)['id'])
        except Exception: pass

CN = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '單': 1}
with open(fp, 'a', encoding='utf-8') as f:
    n = 0
    for x in items:
        cid = x['id']
        if cid in done:
            continue
        layout, ok = '', False
        for attempt in range(2):
            try:
                j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail',
                                 params={'id': cid}, headers=H, timeout=25).json()
                if 'info' in j or 'ware' in j:
                    ok = True
                    lay = ((j.get('info') or {}).get('1') or {}).get('Layout') or {}
                    layout = str(lay.get('value') or '').strip()
                    break
            except Exception:
                pass
            time.sleep(2.0)
        room = None
        m = re.search(r'(\d+|單|一|二|三|四|五)\s*房', layout)
        if m:
            g = m.group(1)
            room = CN.get(g, None) if not g.isdigit() else int(g)
        f.write(json.dumps({'id': cid, 'ok': ok, 'layout': layout, 'room': room}, ensure_ascii=False) + '\n')
        f.flush()
        n += 1
        time.sleep(1.3)
        if n % 40 == 0:
            print(f'{n} done', flush=True)
lay = {}
for ln in open(fp, encoding='utf-8'):
    r = json.loads(ln)
    lay[r['id']] = r
one = [k for k, r in lay.items() if r.get('room') is not None and r['room'] < 2]
nolay = [k for k, r in lay.items() if r.get('room') is None]
print(f'ALL {len(lay)} | 1房以下 {len(one)} | 無格局資料 {len(nolay)}')
print('套房件:', one)
