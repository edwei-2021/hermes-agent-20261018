# 5A-3 1116：章節標的（A∪Bpass）上架狀態雙通道查核（m.591 重導向＋桌面頁）
import json, os, time, requests
B = os.path.expanduser('~/Task5/data/t5a')
sel = json.load(open(B + '/t5a3_sel1116.json'))
pub = {}
for ln in open(B + '/pubfac_dom.jsonl', encoding='utf-8'):
    r = json.loads(ln)
    if r.get('pub') is not None:
        pub[str(r['id'])] = r['pub']
MAIN = {str(x['id']): x for x in json.load(open(B + '/main.json'))}
SE4 = {str(x['id']): x for x in json.load(open(B + '/sel5.json'))}
def uy(x):
    u = x.get('unit') or 0
    return u * 10000 if u and u < 30000 else u
A = sel['A']
Bpass = []
for i in sel['Bcand']:
    x = SE4.get(i)
    if not x:
        continue
    qz = x.get('qz') or 0
    pv = pub.get(i)
    if pv is not None and qz and pv / qz <= 0.201:
        Bpass.append(i)
targets = list(dict.fromkeys(A + Bpass))
print('A', len(A), 'Bpass', len(Bpass), 'targets', len(targets), flush=True)
S = requests.Session()
S.headers.update({'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'})
res = {}
if os.path.exists(B + '/t5a3_status1116.json'):
    res = json.load(open(B + '/t5a3_status1116.json'))
for n, cid in enumerate(targets, 1):
    if cid in res and res[cid] in ('alive', 'dead'):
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
        json.dump(res, open(B + '/t5a3_status1116.json', 'w'), ensure_ascii=False)
        al = sum(1 for v in res.values() if v == 'alive'); de = sum(1 for v in res.values() if v == 'dead')
        print(f'STATUS {n}/{len(targets)} alive={al} dead={de}', flush=True)
    time.sleep(0.9)
json.dump(res, open(B + '/t5a3_status1116.json', 'w'), ensure_ascii=False)
al = sum(1 for v in res.values() if v == 'alive'); de = sum(1 for v in res.values() if v == 'dead')
print(f'STATUS_DONE n={len(res)} alive={al} dead={de}', flush=True)
