# 上架狀態雙通道查核（m.591＋桌面頁）：對象＝前版成員 ∪ 新章成員 → status1120.json
import json, os, time, requests
B = os.path.expanduser('~/Task5/data/t5a1120')
prev = json.load(open(B + '/prev_ids.json'))
targets = list(dict.fromkeys(prev['ALL']
    + [str(x['id']) for f in ('main.json', 'sel5.json', 'verify.json')
       for x in (json.load(open(B + '/' + f, encoding='utf-8')) if os.path.exists(B + '/' + f) else [])]))
print('targets', len(targets), flush=True)
S = requests.Session()
S.headers.update({'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'})
res = {}
if os.path.exists(B + '/status1120.json'):
    res = json.load(open(B + '/status1120.json'))
for n, cid in enumerate(targets, 1):
    if res.get(cid) in ('alive', 'dead'):
        continue
    st = None
    for att in range(3):
        try:
            r = S.get(f'https://m.591.com.tw/v2/sale/{cid}', allow_redirects=True, timeout=20)
            t = r.text
            if 'detail' in r.url and len(t) > 40000 and '591售屋網' in t:
                st = 'alive'; break
            if len(t) < 20000 or '不存在' in t or '已下架' in t or '無此' in t:
                st = 'dead'; break
        except Exception:
            pass
        time.sleep(2 + att * 2)
    if st is None:
        try:
            r = S.get(f'https://sale.591.com.tw/home/house/detail/2/{cid}.html', timeout=20)
            st = 'dead' if (len(r.text) < 20000 or '不存在' in r.text) else 'alive'
        except Exception:
            st = 'unknown'
    res[cid] = st
    if n % 20 == 0:
        json.dump(res, open(B + '/status1120.json', 'w'), ensure_ascii=False)
        al = sum(1 for v in res.values() if v == 'alive'); de = sum(1 for v in res.values() if v == 'dead')
        print(f'STATUS {n}/{len(targets)} alive={al} dead={de}', flush=True)
    time.sleep(0.9)
json.dump(res, open(B + '/status1120.json', 'w'), ensure_ascii=False)
al = sum(1 for v in res.values() if v == 'alive'); de = sum(1 for v in res.values() if v == 'dead')
print(f'STATUS_DONE n={len(res)} alive={al} dead={de}', flush=True)
