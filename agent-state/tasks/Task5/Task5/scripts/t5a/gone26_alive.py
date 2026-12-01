# 26 下架件真偽覆核：detail 頁存活=掃描漏抓（假下架）；404/不存在=真下架
import json, re, os, requests, time
B = os.path.expanduser('~/Task5/data/t5a')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
gone = json.load(open(B + '/gone26.json'))
alive, dead = [], []
for k, g in enumerate(gone):
    i = str(g['id'])
    ok = None
    for attempt in range(2):
        try:
            r = requests.get(f'https://m.591.com.tw/v2/sale/{i}', headers=H, timeout=25, allow_redirects=True)
            final = r.url
            t = r.text
            if 'house/detail' not in final:
                ok = 'redirect?'
            elif re.search(r'物件不存在|已下架|此物件已', t):
                ok = 'dead'
            elif '591售屋網' in t and len(t) > 50000:
                ok = 'alive'
            else:
                ok = 'alive?'
            break
        except Exception as e:
            ok = f'err:{e}'
            time.sleep(3)
    (alive if ok.startswith('alive') else dead).append(i)
    print(f'[{k+1}/26] {i} → {ok}  {g["road"]} 掛{g["price"]}萬')
    time.sleep(1.2)
print(f'\n覆核: 仍掛牌(假下架) {len(alive)} | 真下架 {len(dead)}')
json.dump({'alive': alive, 'dead': dead}, open(B + '/gone26_alive.json', 'w'), ensure_ascii=False, indent=0)
