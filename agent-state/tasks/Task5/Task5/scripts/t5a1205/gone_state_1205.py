# 5A-1205 下架覆核：1120報告件已消失777件 → 抓 detail state（可售/下架/租賃）
import json, os, sys, time, requests, glob

SHARD, NSHARD = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 1)
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/'}
OUT = os.path.expanduser('~/Task5/data/t5a1205')
ids = json.load(open(OUT + '/rep_gone_ids_591.json'))
ids = [str(i) for i in ids]
done = set()
for fp in glob.glob(OUT + '/gone_state_*.jsonl'):
    for ln in open(fp, encoding='utf-8'):
        try:
            done.add(str(json.loads(ln)['id']))
        except Exception:
            pass
todo = [i for i in ids if i not in done]
print(f'[{SHARD}] todo {len(todo)}', flush=True)
f = open(OUT + f'/gone_state_{SHARD}.jsonl', 'a', buffering=1)
for n, hid in enumerate(todo, 1):
    v = {'id': hid}
    try:
        j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail', params={'id': hid}, headers=H, timeout=25).json()
        ware = j.get('ware') or {}
        v['state'] = ware.get('state') or ware.get('status')
        s1 = (j.get('info') or {}).get('1') or {}
        a = ((s1.get('Area') or {}).get('value'))
        v['area'] = a
    except Exception as e:
        v['err'] = str(e)[:50]
    f.write(json.dumps(v, ensure_ascii=False) + '\n')
    if n % 50 == 0:
        print(f'[{SHARD}] {n}/{len(todo)}', flush=True)
    time.sleep(0.35)
f.close()
print('GONE_DONE', SHARD, flush=True)
