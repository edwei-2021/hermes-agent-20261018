# 591租屋 v3 BFF 城市級全量掃描（免行政區 sid；address 帶鎮市區別）
# 用法: rent_scan_v3.py 新竹市 新竹縣   （預設全部 CITY）
import requests, json, time, os, sys
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://rent.591.com.tw/', 'Accept': 'application/json'}
U = 'https://bff-house.591.com.tw/v3/web/rent/list'
OUTD = os.path.expanduser('~/Task3/data/rentpool')
os.makedirs(OUTD, exist_ok=True)
CITY = {'新竹市': 4, '新竹縣': 5}
KEEP = ('id', 'type', 'kind', 'kind_name', 'title', 'price', 'price_unit', 'price_per',
        'floor_name', 'area_name', 'layoutStr', 'fitment_name', 'community_name',
        'address', 'refresh_time', 'role_name', 'url')

def scan(city):
    path = f'{OUTD}/rent_v3_{city}.jsonl'
    done = set()
    if os.path.exists(path):
        for ln in open(path):
            try: done.add(str(json.loads(ln)['id']))
            except Exception: pass
    rid = CITY[city]
    page, short = 1, 0
    f = open(path, 'a')
    while page <= 80:
        j = None
        for a in range(4):
            try:
                r = requests.get(U, params={'timestamp': int(time.time() * 1000), 'regionid': rid,
                                            'group': 0, 'firstRow': 30 * page, 'page': page, 'shType': 'list', 'sort': 1},
                                 headers=H, timeout=25)
                if r.status_code == 200:
                    j = (r.json().get('data') or {})
                    break
                if r.status_code == 429:
                    time.sleep(10 + a * 10)
            except Exception:
                time.sleep(2 + a * 2)
        if j is None:
            print(city, 'FAIL page', page, flush=True); break
        items = j.get('items') or []
        if len(items) < 5:
            short += 1
            if short >= 2: break
        else:
            short = 0
        new = 0
        for it in items:
            sid = str(it.get('id'))
            if sid in done: continue
            r_ = {k: it.get(k) for k in KEEP if k in it}
            r_['city'] = city
            f.write(json.dumps(r_, ensure_ascii=False) + '\n'); done.add(sid); new += 1
        f.flush()
        print(city, f'p{page} total={j.get("total")} new={new} cum={len(done)}', flush=True)
        page += 1
        time.sleep(0.9)
    f.close()
    print('DONE', city, len(done), flush=True)

for c in sys.argv[1:] or list(CITY):
    scan(c)
print('ALL DONE', flush=True)
