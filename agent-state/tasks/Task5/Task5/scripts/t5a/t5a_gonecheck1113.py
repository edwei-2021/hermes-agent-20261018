# 下架嫌疑覆核（假下架事故紀律）：m.591 重導向＋頁長＋標語 雙態判定；只有確認死者才入附錄四
import json, os, time, requests
B = os.path.expanduser('~/Task5/data/t5a')
cands = json.load(open(B + '/gone_candidates_1113.json'))
S = requests.Session()
S.headers.update({'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36'})
alive, dead, unk = [], [], []
for i, e in enumerate(cands):
    cid = str(e['id'])
    st = None
    for attempt in range(3):
        try:
            r = S.get(f'https://m.591.com.tw/v2/sale/{cid}', allow_redirects=True, timeout=20)
            t = r.text
            if 'detail' in r.url and len(t) > 40000 and '591售屋網' in t:
                st = 'alive'; break
            if len(t) < 20000 or '不存在' in t or '已下架' in t or '無此' in t:
                st = 'dead'; break
        except Exception:
            pass
        time.sleep(2 + attempt * 2)
    if st is None:
        # 第二通道：桌面頁
        try:
            r = S.get(f'https://sale.591.com.tw/home/house/detail/2/{cid}.html', timeout=20)
            st = 'dead' if (len(r.text) < 20000 or '不存在' in r.text) else 'alive'
        except Exception:
            st = 'unknown'
    (alive if st == 'alive' else dead if st == 'dead' else unk).append(e)
    if (i + 1) % 25 == 0:
        print(f'{i+1}/{len(cands)} alive={len(alive)} dead={len(dead)} unk={len(unk)}', flush=True)
    time.sleep(1.0)
json.dump(dead, open(B + '/gone_in_report_1113.json', 'w'), ensure_ascii=False)
d = json.load(open(B + '/pool_diff_1113.json'))
d.update({'gone_alive': len(alive), 'gone_dead': len(dead), 'gone_unknown': len(unk)})
json.dump(d, open(B + '/pool_diff_1113.json', 'w'), ensure_ascii=False)
json.dump(alive, open(B + '/gone_alive_1113.json', 'w'), ensure_ascii=False)
print(f'GONECHECK_DONE alive={len(alive)} dead={len(dead)} unknown={len(unk)}')
