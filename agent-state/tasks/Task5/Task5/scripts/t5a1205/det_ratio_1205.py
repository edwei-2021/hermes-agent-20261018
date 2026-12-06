# 5A-1205 補抓 RatioRate（頁面直接公設比）→ det_ratio_1205_{s}.jsonl（可續跑、3分片）
import json, os, sys, time, requests, glob

SHARD, NSHARD = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 1)
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/'}
OUT = os.path.expanduser('~/Task5/data/t5a1205')
ids = [int(c['id']) for c in json.load(open(OUT + '/needfetch_1205.json'))]
ids = [i for n, i in enumerate(ids) if n % NSHARD == SHARD]
done = set()
for fp in glob.glob(OUT + '/det_ratio_1205_*.jsonl'):
    for ln in open(fp, encoding='utf-8'):
        try:
            done.add(json.loads(ln)['id'])
        except Exception:
            pass
todo = [i for i in ids if i not in done]
print(f'[{SHARD}] todo {len(todo)}', flush=True)
f = open(OUT + f'/det_ratio_1205_{SHARD}.jsonl', 'a', buffering=1)
slp = 0.35
consec = 0
for n, hid in enumerate(todo, 1):
    v = {'id': hid}
    try:
        j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail', params={'id': hid}, headers=H, timeout=25).json()
        s3 = (j.get('info') or {}).get('3') or {}
        v['rr'] = ((s3.get('RatioRate') or {}).get('value') or '').strip() or None
        consec = 0
    except Exception as e:
        v['err'] = str(e)[:60]
        consec += 1
        if consec >= 3:
            time.sleep(8); consec = 0; slp = min(slp * 2, 3.0)
    f.write(json.dumps(v, ensure_ascii=False) + '\n')
    if n % 100 == 0:
        print(f'[{SHARD}] {n}/{len(todo)}', flush=True)
    time.sleep(slp)
f.close()
print('RATIO_DONE', SHARD, flush=True)
