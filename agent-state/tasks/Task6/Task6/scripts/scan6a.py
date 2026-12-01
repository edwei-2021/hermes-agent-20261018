# 任務6A 全北市住宅掛牌現掃（≤3000萬，type=2 category=1 regionid=1）→ data/6a/scan6a.jsonl
# BFF 分價帶 firstRow；正典參照 t5a_scan1113：total 硬停＋越界防呆（firstRow 越界會靜默洩全市）
import requests, json, time, os
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/', 'Accept': 'application/json'}
U = 'https://bff-house.591.com.tw/v1/web/sale/list'
OUT = os.path.expanduser('~/Task6/data/6a')
os.makedirs(OUT, exist_ok=True)
BANDS = [(0, 600), (600, 1200), (1200, 1800), (1800, 2400), (2400, 3000)]
KEEP = ('houseid', 'type', 'title', 'section_name', 'street_name', 'price', 'unitprice',
        'shape_name', 'floor', 'address', 'community_name', 'area', 'room', 'houseage',
        'tag', 'posttime', 'is_pro_advertisement')
path = f'{OUT}/scan6a.jsonl'
seen = set()
f = open(path, 'w', encoding='utf-8')
tot = 0
for lo, hi in BANDS:
    off, total, band_n = 0, None, 0
    while total is None or off < total:
        p = {'type': 2, 'category': 1, 'regionid': 1, 'price': f'{lo}_{hi}',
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
                    continue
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
print(f'SCAN6A_DONE total={tot}', flush=True)
