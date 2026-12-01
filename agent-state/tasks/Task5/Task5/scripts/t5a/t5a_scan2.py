# 任務5A 原始資料完整性重掃（Ed 11-10 更正要求）：全新基線重抓 0-3000萬 全池 → 與舊池 diff
import requests, json, time, os
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/', 'Accept': 'application/json'}
U = 'https://bff-house.591.com.tw/v1/web/sale/list'
OUT = os.path.expanduser('~/Task5/data/t5a')
BANDS = [(0, 600), (600, 1200), (1200, 1800), (1800, 2400), (2400, 3000)]
RID = 1
KEEP = ('houseid', 'type', 'is_newhouse', 'title', 'region_name', 'section_name', 'street_name',
        'price', 'unitprice', 'build_purpose', 'shape_name', 'floor', 'address', 'has_carport',
        'price_has_carport', 'community_name', 'area', 'room', 'houseage', 'tag', 'company',
        'posttime', 'is_pro_advertisement')
path = f'{OUT}/台北市_v2.jsonl'
seen = set()
f = open(path, 'w', buffering=1)
gtot = ggot = 0
for lo, hi in BANDS:
    off, total = 0, None
    got = 0
    while True:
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
            if t['houseid'] in seen:
                continue
            seen.add(t['houseid'])
            got += 1
            f.write(json.dumps({k: t.get(k) for k in KEEP}, ensure_ascii=False) + '\n')
        off += max(len(lst), 1)
        if off >= total:
            break
        time.sleep(0.35)
    gtot += total or 0
    ggot += got
    print(f'band {lo}-{hi} 收 {got} / 宣稱 {total} 落差 {total - got}', flush=True)
f.close()
print(f'V2 全池 {gtot} 宣稱 / 實收 {ggot}')
# diff 舊池
old = set()
for ln in open(f'{OUT}/台北市.jsonl', encoding='utf-8'):
    try:
        old.add(json.loads(ln)['houseid'])
    except Exception:
        pass
new = {json.loads(ln)['houseid'] for ln in open(path, encoding='utf-8')}
print(f'舊池 {len(old)} | 新池 {len(new)} | 新增 {len(new - old)} | 下架 {len(old - new)}')
json.dump({'added': sorted(new - old), 'gone': sorted(old - new)}, open(f'{OUT}/pool_diff.json', 'w'))
