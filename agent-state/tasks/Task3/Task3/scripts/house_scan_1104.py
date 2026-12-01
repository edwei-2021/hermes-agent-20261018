# 任務3 正常銷售房屋 591 BFF API 全量掃描（總價 0–3000 萬，兩市）— 2026-11-03
import requests, json, time, os, sys, math
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/', 'Accept': 'application/json'}
U = 'https://bff-house.591.com.tw/v1/web/sale/list'
OUT = os.path.expanduser('~/Task3/data/scan_1104')
os.makedirs(OUT, exist_ok=True)
BANDS = [(0, 500), (500, 1000), (1000, 1500), (1500, 2000), (2000, 3000)]
CITY = {'台南市': 15, '高雄市': 17}
KEEP = ('houseid', 'type', 'is_newhouse', 'title', 'region_name', 'section_name', 'street_name',
        'price', 'unitprice', 'build_purpose', 'shape_name', 'floor', 'address', 'has_carport',
        'price_has_carport', 'community_name', 'area', 'room', 'houseage', 'tag', 'company',
        'posttime', 'is_pro_advertisement')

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
        off, total = 0, None
        # ⚠ 591 BFF list API 忽略 page 參數（任何 page 都回同批）；分頁正典＝firstRow 為 0-based offset
        while True:
            p = {'type': 2, 'category': 1, 'regionid': rid, 'price': f'{lo}_{hi}',
                 'firstRow': off, 'shType': 'list', 'sort': 1}
            j = None
            for attempt in range(4):
                try:
                    r = requests.get(U, params=p, headers=H, timeout=25)
                    j = r.json()
                    if j.get('status') == 1: break
                except Exception:
                    pass
                time.sleep(2 + attempt * 2)
            if j is None or j.get('status') != 1:
                print(f'{city} {lo}-{hi} p{page} GIVEUP', flush=True); break
            d = j['data']
            if total is None:
                total = int(d.get('total') or 0)
                print(f'{city} {lo}-{hi} total={total}', flush=True)
            lst = d.get('house_list') or []
            if not lst: break
            for t in lst:
                if t.get('type') != '2': continue      # 只留中古屋，排除新建案/廣告
                if t['houseid'] in done: continue
                done.add(t['houseid'])
                f.write(json.dumps({k: t.get(k) for k in KEEP}, ensure_ascii=False) + '\n')
            if off + max(len(lst), 1) >= total: break
            off += max(len(lst), 1)   # 依原始回傳窗口推進（含置頂廣告列）
            time.sleep(0.35)
        print(f'{city} band {lo}-{hi} done ({len(done)} cum)', flush=True)
    f.close()
    print(f'{city} ALL DONE {len(done)}', flush=True)

if __name__ == '__main__':
    for c in sys.argv[1:] or ['台南市', '高雄市']:
        scan(c)
