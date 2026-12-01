# 5B-20935964 / 5B-20817228 存活雙通道覆核
import json, os, re, requests

sel = json.load(open(os.path.expanduser('~/Task5B/data/t5b/sel5b.json')))
S = {str(y['id']): y for y in sel}
for tid in ('20817228',):
    if tid in S:
        print('DETAIL', tid, json.dumps(S[tid], ensure_ascii=False))

H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
for tid in ('20935964', '20817228'):
    # BFF detail
    try:
        j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail', params={'id': tid}, headers=H, timeout=15).json()
        info = j.get('info') or {}
        ware = j.get('ware') or {}
        title = ware.get('title') or info.get('title') or ''
        status = info.get('status')
        print(f'BFF {tid}: status={status} title={title[:40]!r} price={ware.get("price")}')
    except Exception as e:
        print(f'BFF {tid}: ERR {e}')
    # m.591 通道
    try:
        r = requests.get(f'https://m.591.com.tw/v2/sale/{tid}', headers=H, timeout=15, allow_redirects=True)
        body = r.text
        alive = len(body) > 50000 and '591售屋網' in body
        off = ('已下架' in body[:3000]) or (len(body) < 20000)
        print(f'M591 {tid}: len={len(body)} final_url={r.url[:80]} alive={alive} offhint={off}')
    except Exception as e:
        print(f'M591 {tid}: ERR {e}')
    # desktop 通道
    try:
        r = requests.get(f'https://sale.591.com.tw/home/house/detail/2/{tid}.html', headers=H, timeout=15)
        t = r.text
        gone = '頁面不存在' in t or len(t) < 20000
        print(f'DESKTOP {tid}: len={len(t)} gone={gone} title={re.search(r"<title>(.*?)</title>", t).group(1)[:50] if re.search(r"<title>(.*?)</title>", t) else ''}')
    except Exception as e:
        print(f'DESKTOP {tid}: ERR {e}')
