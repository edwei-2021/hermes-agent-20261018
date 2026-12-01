# 591租屋網 3區（大同2/中山3/松山4）在刊登租盤 id 全量清單（JSON-LD itemList，page=SSR）
import requests, re, json, time, os, sys
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'
H = {'User-Agent': UA, 'Accept': 'text/html'}
B = os.path.expanduser('~/Task5/data/t5a1120')
SECS = {'大同區': 2, '中山區': 3, '松山區': 4, '中正區': 1, '大安區': 5, '信義區': 7}
out = {}
for name, sid in SECS.items():
    ids, page, short = [], 1, 0
    while True:
        url = f'https://rent.591.com.tw/list?region=1&section={sid}&page={page}'
        j = None
        for a in range(4):
            try:
                r = requests.get(url, headers=H, timeout=25)
                if r.status_code == 200 and len(r.text) > 150000:
                    j = r.text
                    break
            except Exception:
                pass
            time.sleep(2 + a * 2)
        if j is None:
            print(f'{name} p{page} FAIL', flush=True)
            break
        got = []
        for m in re.finditer(r'"itemListElement":\[(.*?)\]', j, re.S):
            got = re.findall(r'rent\.591\.com\.tw/(\d{6,})', m.group(1))
            if got:
                break
        if len(got) < 15:
            short += 1
            if short >= 2:
                break
        else:
            short = 0
        for x in got:
            if x not in ids:
                ids.append(x)
        print(f'{name} p{page} +{len(got)} cum={len(ids)}', flush=True)
        page += 1
        time.sleep(0.6)
        if page > 300:
            break
    out[name] = ids
json.dump(out, open(B + '/rent_ids_3r.json', 'w'))
print('IDS_DONE', {k: len(v) for k, v in out.items()})
