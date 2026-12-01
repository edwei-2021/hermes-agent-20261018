# 任務6A 步驟1：台北市全價格帶 591 在售扫描（BFF firstRow offset 正典；含高價帶因為6A不限總價）
import json, os, time, requests

U = 'https://bff-house.591.com.tw/v1/web/sale/list'
OUT = os.path.expanduser('~/Task6A/data/t6a')
os.makedirs(OUT, exist_ok=True)
BANDS = [(0, 600), (600, 1200), (1200, 1800), (1800, 2400), (2400, 3000),
         (3000, 3500), (3500, 4500), (4500, 6000), (6000, 99999)]
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36',
     'Referer': 'https://sale.591.com.tw/', 'Accept': 'application/json'}
KEEP = ('houseid', 'type', 'is_newhouse', 'title', 'region_name', 'section_name', 'street_name',
        'price', 'unitprice', 'build_purpose', 'shape_name', 'floor', 'address', 'has_carport',
        'price_has_carport', 'community_name', 'area', 'room', 'houseage', 'tag', 'company',
        'posttime', 'is_pro_advertisement')

def scan():
    path = f'{OUT}/台北市_sale_6A1113.jsonl'
    done = set()
    if os.path.exists(path):
        for ln in open(path, encoding='utf-8'):
            try: done.add(json.loads(ln)['houseid'])
            except Exception: pass
    f = open(path, 'a', buffering=1)
    for lo, hi in BANDS:
        off, total = 0, None
        while total is None or off < total:  # 11-13 BFF 防呆：越界靜默解除價格過濾
            p = {'type': 2, 'category': 1, 'regionid': 1, 'price': f'{lo}_{hi}',
                 'firstRow': off, 'shType': 'list', 'sort': 1}
            j = None
            for attempt in range(5):
                try:
                    j = requests.get(U, params=p, headers=H, timeout=25).json()
                    if j.get('status') == 1: break
                except Exception: pass
                time.sleep(2 + attempt * 2)
            if j is None or j.get('status') != 1:
                print(f'band {lo}-{hi} off={off} GIVEUP', flush=True); break
            d = j['data']
            if total is None:
                total = int(d.get('total') or 0)
                print(f'band {lo}-{hi} total={total}', flush=True)
            lst = d.get('house_list') or []
            if not lst: break
            for t in lst:
                if t.get('type') != '2': continue
                if not (lo <= float(t.get('price') or 0) <= hi): continue  # 逐列價格防呆
                hid = t.get('houseid')
                if not hid or hid in done: continue
                done.add(hid)
                f.write(json.dumps({k: t.get(k) for k in KEEP}, ensure_ascii=False) + '\n')
            off += len(lst)
            if off >= total: break
            time.sleep(0.55)
    print('SALE_SCAN_DONE', len(done), flush=True)

if __name__ == '__main__':
    scan()
