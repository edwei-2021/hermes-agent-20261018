# 5A redo 1120 — S2b：新掛件補 pin 座標（BFF detail positionRound），增量 newpins.jsonl
import json, os, time, requests
B = os.path.expanduser('~/Task5/data/t5a')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36',
     'Referer': 'https://sale.591.com.tw/', 'Accept': 'application/json, text/plain, */*'}
s1 = json.load(open(f'{B}/t5a3_redo1120_s1.json'))
todo = [str(i) for i in s1['A_new'] + s1['B_new']]
have = set()
if os.path.exists(f'{B}/newpins.jsonl'):
    for ln in open(f'{B}/newpins.jsonl', encoding='utf-8'):
        try: have.add(str(json.loads(ln)['id']))
        except Exception: pass
todo = [i for i in todo if i not in have]
print('todo', len(todo), flush=True)
f = open(f'{B}/newpins.jsonl', 'a', encoding='utf-8', buffering=1)
ok = bad = 0
for n, hid in enumerate(todo, 1):
    got = False
    for a in range(3):
        try:
            j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail',
                             params={'id': hid, 'timestamp': int(time.time()*1000), '__v__': 1},
                             headers=H, timeout=25).json()
            loc = j.get('location') or {}
            la, lo = loc.get('lat') or loc.get('latitude'), loc.get('lng') or loc.get('longitude')
            w = j.get('ware') or {}
            if la and lo:
                f.write(json.dumps({'id': hid, 'lat': float(la), 'lng': float(lo)})+'\n'); ok += 1; got = True; break
            if w:
                f.write(json.dumps({'id': hid, 'nopin': True})+'\n'); bad += 1; got = True; break
        except Exception: pass
        time.sleep(2 + a*2)
    if not got:
        f.write(json.dumps({'id': hid, 'nopin': True})+'\n'); bad += 1
    if n % 40 == 0: print(f'PINS1120 {n}/{len(todo)} ok={ok} nopin={bad}', flush=True)
    time.sleep(0.7)
print(f'PINS1120_DONE ok={ok} nopin={bad}', flush=True)
