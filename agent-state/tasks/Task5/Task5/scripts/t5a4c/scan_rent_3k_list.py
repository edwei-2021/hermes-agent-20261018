# 任務5A-4c：591 套房（獨立kind=2＋分租kind=3）×6區 列表 SSR 抽取 → rent3k_list.jsonl（可續跑）
import requests, re, json, time, os
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'
H = {'User-Agent': UA}
B = os.path.expanduser('~/Task5/data/t5a4c')
os.makedirs(B, exist_ok=True)
OUT = B + '/rent3k_list.jsonl'
SECS = {'中正區': 1, '大同區': 2, '中山區': 3, '松山區': 4, '大安區': 5, '信義區': 7}
KINDS = {2: '獨立套房', 3: '分租套房'}
done = set()
if os.path.exists(OUT):
    for ln in open(OUT, encoding='utf-8'):
        try: done.add(str(json.loads(ln)['id']))
        except Exception: pass
def get(url, tries=4):
    for a in range(tries):
        try:
            r = requests.get(url, headers=H, timeout=25)
            if r.status_code == 200 and len(r.text) > 150000:
                return r.text
        except Exception: pass
        time.sleep(2 + a * 2)
    return None
f = open(OUT, 'a', encoding='utf-8')
for sec, sid in SECS.items():
    for kind, kname in KINDS.items():
        page, short = 1, 0
        while True:
            h = get(f'https://rent.591.com.tw/list?region=1&section={sid}&kind={kind}&page={page}')
            if h is None:
                print(f'{sec} k{kind} p{page} FAIL', flush=True); break
            chunks = h.split('<div class="item" data-id="')[1:]
            if len(chunks) < 5:
                short += 1
                if short >= 2: break
                page += 1; continue
            short = 0
            for c in chunks:
                mid = re.match(r'(\d{6,8})', c)
                if not mid: continue
                hid = mid.group(1)
                if hid in done: continue
                seg = c[:6000]
                txt = re.sub(r'<[^>]+>', '|', seg)
                rent = re.search(r'([\d,]{4,10})\s*元/(?:月|坪)', txt)
                pg = re.search(r'([\d.]+)\s*坪', txt)
                addr = re.search(r'(台北市[^|]{2,40}?|' + sec[:3] + r'[^|]{2,38}?)(?:\||$)', txt)
                lay = re.search(r'(\d房\d*廳?\d*衛?)', txt)
                fl = re.search(r'(\d+(?:-\d+)?樓/共?\d+樓|\d+樓共\d+樓|B\d+樓?[^|]{0,8}樓)', txt)
                f.write(json.dumps({'id': hid, 'sec': sec, 'kind': kname,
                    'rent_txt': rent.group(1).replace(',', '') if rent else None,
                    'ping': float(pg.group(1)) if pg else None,
                    'addr_txt': (addr.group(1).strip() if addr else ''),
                    'layout': lay.group(1) if lay else '', 'floor': fl.group(1) if fl else '',
                    'page': page}, ensure_ascii=False) + '\n')
                done.add(hid)
            f.flush()
            print(f'{sec} k{kind} p{page} cum={len(done)}', flush=True)
            page += 1
            time.sleep(0.55)
            if page > 120: break
f.close()
print('LIST_DONE', len(done))
