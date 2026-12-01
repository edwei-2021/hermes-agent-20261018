# 任務5A-3：電梯建築 257 件 BFF 明細重試抓取（主建物/附屬建物→公設比）
# 本機 IP 今日被限流：data=null 時指數退避重試；抓到即存 raw info
import json, os, re, time, requests
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/'}
D = os.path.expanduser('~/Task5/data/t5a1120')
sel5 = json.load(open(D + '/sel5.json'))
def uy(x):
    u = x.get('unit') or 0
    return u * 10000 if u and u < 30000 else u
ids = [str(x['id']) for x in sel5 if 0 < uy(x) <= 1_100_000]
OUT = D + '/pubfac_raw.jsonl'
done = set()
if os.path.exists(OUT):
    for ln in open(OUT, encoding='utf-8'):
        try:
            done.add(str(json.loads(ln)['id']))
        except Exception:
            pass
todo = [i for i in ids if i not in done]
print('targets', len(ids), 'todo', len(todo), flush=True)
f = open(OUT, 'a', buffering=1)
slept = 0
for n, hid in enumerate(todo):
    ok = False
    for att in range(6):
        try:
            j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail', params={'id': hid}, headers=H, timeout=25).json()
        except Exception:
            time.sleep(10); continue
        d = j.get('data') or {}
        inf = d.get('info') or {}
        if inf:
            rec = {'id': hid, 'info': inf, 'ware': d.get('ware') or {}}
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
            if slept == 0 and n == 0:
                print('FIRST_KEYS', {k: [list(v.keys())] for k, v in list(inf.items())[:4]}, flush=True)
            ok = True
            break
        s = 10 + att * 10
        time.sleep(s); slept += 1
    if n % 20 == 0:
        print(f'PUBFAC {n}/{len(todo)} slept={slept}', flush=True)
    time.sleep(1.2)
print('PUBFAC_DONE done_total=', len(done) + len(todo), flush=True)
