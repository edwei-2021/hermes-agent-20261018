# 補抓缺公設數據的電梯件（pubfac_todo.json，BFF detail，帶退避；抓不到標 nospec 續跑）
import json, os, time, requests
D = os.path.expanduser('~/Task5/data/t5a1120')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/', 'Accept': 'application/json, text/plain, */*'}
todo = json.load(open(D + '/pubfac_todo.json', encoding='utf-8'))
def num(x):
    try:
        return float(str(x).replace(',', ''))
    except Exception:
        return None
f = open(D + '/pubfac_dom.jsonl', 'a', encoding='utf-8', buffering=1)
okn = bad = 0
for n, hid in enumerate(todo, 1):
    got = False
    for att in range(4):
        try:
            j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail',
                             params={'id': hid, 'timestamp': int(time.time() * 1000), '__v__': 1},
                             headers=H, timeout=25).json()
        except Exception:
            time.sleep(3 + att * 2)
            continue
        w = j.get('ware') or {}
        at = j.get('areaTips') or {}
        main = num((at.get('mainarea') or {}).get('value')) or (w.get('mainarea') or 0) or None
        aux = num((at.get('subarea') or {}).get('value'))
        pub = num((at.get('pubarea') or {}).get('value')) or (w.get('pubarea') or 0) or None
        if pub:
            f.write(json.dumps({'id': hid, 'main': main, 'aux': aux, 'pub': pub}, ensure_ascii=False) + '\n')
            okn += 1
            got = True
            break
        if w:
            f.write(json.dumps({'id': hid, 'nospec': True}, ensure_ascii=False) + '\n')
            bad += 1
            got = True
            break
        time.sleep(2 + att * 2)
    if not got:
        f.write(json.dumps({'id': hid, 'nospec': True}, ensure_ascii=False) + '\n')
        bad += 1
    time.sleep(1.5)
    if n % 5 == 0:
        print(f'PF2 {n}/{len(todo)} ok={okn} nospec={bad}', flush=True)
print(f'PF2_DONE ok={okn} nospec={bad}')
