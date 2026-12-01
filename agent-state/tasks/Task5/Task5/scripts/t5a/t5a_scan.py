# 任務5A 步驟1：台北市 591 BFF 全量掃描（0–3000萬，零預篩：全部入池，形態篩選留到本地且留帳）
import requests, json, time, os, sys
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA, 'Referer': 'https://sale.591.com.tw/', 'Accept': 'application/json'}
U = 'https://bff-house.591.com.tw/v1/web/sale/list'
OUT = os.path.expanduser('~/Task5/data/t5a')
os.makedirs(OUT, exist_ok=True)
BANDS = [(0, 600), (600, 1200), (1200, 1800), (1800, 2400), (2400, 3000), (3000, 3600)]
RID = 1  # 台北市
KEEP = ('houseid', 'type', 'is_newhouse', 'title', 'region_name', 'section_name', 'street_name',
        'price', 'unitprice', 'build_purpose', 'shape_name', 'floor', 'address', 'has_carport',
        'price_has_carport', 'community_name', 'area', 'room', 'houseage', 'tag', 'company',
        'posttime', 'is_pro_advertisement')

def scan():
    path = f'{OUT}/台北市.jsonl'
    done = set()
    if os.path.exists(path):
        for ln in open(path, encoding='utf-8'):
            try: done.add(json.loads(ln)['houseid'])
            except Exception: pass
    f = open(path, 'a', buffering=1)
    for lo, hi in BANDS:
        off, total = 0, None
        # ⚠ BFF 忽略 page；分頁正典＝firstRow 0-based offset
        # ⚠⚠ 11-13 BFF 新行為：firstRow 超過篩選 total 會靜默解除 price 過濾洩回全市→必須 off<total 硬停
        while total is None or off < total:
            p = {'type': 2, 'category': 1, 'regionid': RID, 'price': f'{lo}_{hi}',
                 'firstRow': off, 'shType': 'list', 'sort': 1}
            j = None
            for attempt in range(4):
                try:
                    j = requests.get(U, params=p, headers=H, timeout=25).json()
                    if j.get('status') == 1: break
                except Exception: pass
                time.sleep(2 + attempt * 2)
            if j is None or j.get('status') != 1:
                print(f'{lo}-{hi} off={off} GIVEUP', flush=True); break
            d = j['data']
            if total is None:
                total = int(d.get('total') or 0)
                print(f'band {lo}-{hi} total={total}', flush=True)
            lst = d.get('house_list') or []
            if not lst: break
            for t in lst:
                if t.get('type') != '2': continue
                try:
                    if not (lo <= float(t.get('price') or 0) <= hi): continue  # 越界洩漏防呆
                except Exception: continue
                if t['houseid'] in done: continue
                done.add(t['houseid'])
                f.write(json.dumps({k: t.get(k) for k in KEEP}, ensure_ascii=False) + '\n')
            if off + max(len(lst), 1) >= total: break
            off += max(len(lst), 1)
            time.sleep(0.35)
        print(f'band {lo}-{hi} done ({len(done)} cum)', flush=True)
    f.close()
    print(f'台北市 ALL DONE {len(done)}', flush=True)

scan()
