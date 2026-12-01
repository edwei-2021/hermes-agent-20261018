# 任務5A 11-13 全量重掃：全新快照 台北市_1113.jsonl（與基線 台北市(_v2).jsonl 雙向 diff 用）
# 參數正典沿用地圖 t5a_scan.py：type=2&category=1&regionid=1&price=lo_hi&firstRow&sort=1；status==1；house_list
import requests, json, time, os
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/', 'Accept': 'application/json'}
U = 'https://bff-house.591.com.tw/v1/web/sale/list'
OUT = os.path.expanduser('~/Task5/data/t5a')
BANDS = [(0, 600), (600, 1200), (1200, 1800), (1800, 2400), (2400, 3000), (3000, 3600)]
RID = 1
KEEP = ('houseid', 'type', 'is_newhouse', 'title', 'region_name', 'section_name', 'street_name',
        'price', 'unitprice', 'build_purpose', 'shape_name', 'floor', 'address', 'has_carport',
        'price_has_carport', 'community_name', 'area', 'room', 'houseage', 'tag', 'company',
        'posttime', 'is_pro_advertisement')
path = f'{OUT}/台北市_1113.jsonl'
seen = set()
f = open(path, 'w', encoding='utf-8')
tot = 0
for lo, hi in BANDS:
    off, total, band_n = 0, None, 0
    # ⚠⚠ 11-13 BFF 新行為：firstRow 超過篩選 total 會靜默解除 price 過濾洩回全市→硬停
    while total is None or off < total:
        p = {'type': 2, 'category': 1, 'regionid': RID, 'price': f'{lo}_{hi}',
             'firstRow': off, 'shType': 'list', 'sort': 1}
        j = None
        for attempt in range(4):
            try:
                j = requests.get(U, params=p, headers=H, timeout=25).json()
                if j.get('status') == 1:
                    break
            except Exception:
                pass
            time.sleep(2 + attempt * 2)
        if j is None or j.get('status') != 1:
            print(f'{lo}-{hi} off={off} GIVEUP', flush=True)
            break
        d = j['data']
        if total is None:
            total = int(d.get('total') or 0)
            print(f'band {lo}-{hi} total={total}', flush=True)
        lst = d.get('house_list') or []
        if not lst:
            break
        for t in lst:
            if t.get('type') != '2':
                continue
            try:
                if not (lo <= float(t.get('price') or 0) <= hi):
                    continue  # 越界洩漏防呆
            except Exception:
                continue
            hid = str(t.get('houseid'))
            if hid in seen:
                continue
            seen.add(hid)
            f.write(json.dumps({k: t.get(k) for k in KEEP}, ensure_ascii=False) + '\n')
            band_n += 1
            tot += 1
        off += len(lst)
        f.flush()
        time.sleep(1.2)
    print(f'BAND_DONE {lo}-{hi} new={band_n} cum={tot}', flush=True)
f.close()
print(f'SCAN1113_DONE total={tot}', flush=True)
