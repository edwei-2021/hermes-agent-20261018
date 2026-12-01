# 任務3A：591 sale.591 城市級 API 全量掃描（價格帶×分頁，sort=total_asc）
import requests, json, time, os, sys
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/', 'Accept': 'application/json'}
U = 'https://bff-house.591.com.tw/v1/web/sale/list'
OUT = os.path.expanduser('~/Task3/data/salepool')
os.makedirs(OUT, exist_ok=True)
BANDS = [(0, 500), (500, 1000), (1000, 1500), (1500, 2000), (2000, 4000), (4000, 10000)]
CITY = {'台南市': 15, '高雄市': 17, '台北市': 1, '新竹市': 4, '新竹縣': 5}
KEEP = ('houseid', 'type', 'is_newhouse', 'title', 'section_name', 'street_name', 'price',
        'unitprice', 'show_unitprice', 'build_purpose', 'area', 'room', 'houseage', 'posttime',
        'refreshtime', 'label', 'tag', 'company', 'is_pro_advertisement')

def scan(city):
    path = f'{OUT}/{city}.jsonl'
    done = set()
    if os.path.exists(path):
        for ln in open(path):
            try: done.add(json.loads(ln)['houseid'])
            except Exception: pass
    f = open(path, 'a', buffering=1)
    rid = CITY[city]
    for lo, hi in BANDS:
        page, total = 1, None
        while True:
            p = {'type': 2, 'category': 1, 'regionid': rid, 'price': f'{lo}_{hi}',
                 'firstRow': 30, 'page': page, 'shType': 'list', 'sort': 1}
            for attempt in range(3):
                try:
                    j = requests.get(U, params=p, headers=H, timeout=25).json()
                    break
                except Exception:
                    time.sleep(2 + attempt * 3); j = None
            if j is None or j.get('status') != 1:
                print(city, lo, hi, 'FAIL page', page, flush=True); break
            d = j['data']; total = int(d.get('total') or 0)
            hl = d.get('house_list') or []
            if not hl: break
            for h in hl:
                hid = h.get('houseid')
                if not hid or hid in done: continue
                done.add(hid)
                r = {k: h.get(k) for k in KEEP}
                r['city'] = city; r['band'] = f'{lo}_{hi}'
                f.write(json.dumps(r, ensure_ascii=False) + '\n')
            print(f'{city} {lo}_{hi} p{page} total={total} got={len(hl)} uniq={len(done)}', flush=True)
            if page * 30 >= total: break
            page += 1
            time.sleep(0.45)
            if page > 80: break
    f.close()
    print('DONE', city, len(done), flush=True)

for c in sys.argv[1:] or list(CITY):
    scan(c)
print('ALL DONE', flush=True)
