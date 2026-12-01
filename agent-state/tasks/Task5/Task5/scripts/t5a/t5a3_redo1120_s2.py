# 5A redo 1120 — S2：補抓新掛電梯候選之公設比（BFF detail ware/areaTips；空回應 m.591 判生死）增量附掛 pubfac_dom.jsonl
import json, os, time, requests
B = os.path.expanduser('~/Task5/data/t5a')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36',
     'Referer': 'https://sale.591.com.tw/', 'Accept': 'application/json, text/plain, */*'}
s1 = json.load(open(f'{B}/t5a3_redo1120_s1.json'))
have = set()
for ln in open(f'{B}/pubfac_dom.jsonl', encoding='utf-8'):
    have.add(str(json.loads(ln)['id']))
todo = [i for i in s1['B_new'] if str(i) not in have]
print('todo', len(todo), flush=True)
S = requests.Session(); S.headers.update({'User-Agent': H['User-Agent']})
def num(v):
    try: return float(str(v).replace('坪', '').strip())
    except Exception: return None
def alive_check(cid):
    for att in range(3):
        try:
            r = S.get(f'https://m.591.com.tw/v2/sale/{cid}', allow_redirects=True, timeout=20)
            t = r.text
            if 'detail' in r.url and len(t) > 40000 and '591售屋網' in t: return True
            if len(t) < 20000 or '不存在' in t or '已下架' in t or '無此' in t: return False
        except Exception: pass
        time.sleep(2 + att * 2)
    try:
        r = S.get(f'https://sale.591.com.tw/home/house/detail/2/{cid}.html', timeout=20)
        return not (len(r.text) < 20000 or '不存在' in r.text)
    except Exception: return None
f = open(f'{B}/pubfac_dom.jsonl', 'a', encoding='utf-8', buffering=1)
np_ = ng = nn = 0
for n, hid in enumerate(todo, 1):
    got = False
    for att in range(4):
        try:
            j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail',
                             params={'id': hid, 'timestamp': int(time.time()*1000), '__v__': 1},
                             headers=H, timeout=25).json()
        except Exception:
            time.sleep(3 + att*2); continue
        w = j.get('ware') or {}; at = j.get('areaTips') or {}
        main = num((at.get('mainarea') or {}).get('value')) or (w.get('mainarea') or 0) or None
        aux = num((at.get('subarea') or {}).get('value'))
        pub = num((at.get('pubarea') or {}).get('value')) or (w.get('pubarea') or 0) or None
        if pub:
            f.write(json.dumps({'id': hid, 'main': main, 'aux': aux, 'pub': pub}, ensure_ascii=False)+'\n'); np_ += 1; got = True; break
        if w:
            f.write(json.dumps({'id': hid, 'nospec': True})+'\n'); nn += 1; got = True; break
        time.sleep(2 + att*2)
    if not got:
        st = alive_check(hid)
        f.write(json.dumps({'id': hid, 'gone': True})+'\n' if st is False else json.dumps({'id': hid, 'nospec': True})+'\n')
        ng += st is False; nn += st is not False
    if n % 20 == 0:
        print(f'PUBFAC1120 {n}/{len(todo)} spec={np_} nospec={nn} gone={ng}', flush=True)
    time.sleep(0.9)
print(f'PUBFAC1120_DONE spec={np_} nospec={nn} gone={ng}', flush=True)
