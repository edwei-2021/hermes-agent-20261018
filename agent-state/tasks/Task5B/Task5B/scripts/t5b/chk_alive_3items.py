# 5B-20936483 存活覆核 + 3件同實體掃描池查找
import json, os, re, requests

B = os.path.expanduser('~/Task5B/data/t5b')
sel = json.load(open(B + '/sel5b.json'))
S = {str(y['id']): y for y in sel}
T = '20936483'
print('IN_SEL:', T in S)
if T in S:
    print('DETAIL', json.dumps(S[T], ensure_ascii=False))
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
try:
    j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail', params={'id': T}, headers=H, timeout=15).json()
    info = j.get('info') or {}
    ware = j.get('ware') or {}
    print(f"BFF {T}: status={info.get('status')} title={(ware.get('title') or '')[:40]!r} price={ware.get('price')} addr={ware.get('address')}")
except Exception as e:
    print(f'BFF {T}: ERR {e}')
try:
    r = requests.get(f'https://m.591.com.tw/v2/sale/{T}', headers=H, timeout=15, allow_redirects=True)
    body = r.text
    print(f"M591 {T}: len={len(body)} alive={len(body) > 50000 and '591售屋網' in body} offhint={'已下架' in body[:3000] or len(body) < 20000}")
except Exception as e:
    print(f'M591 {T}: ERR {e}')
try:
    r = requests.get(f'https://sale.591.com.tw/home/house/detail/2/{T}.html', headers=H, timeout=15)
    t = r.text
    m = re.search(r'<title>(.*?)</title>', t)
    print(f"DESKTOP {T}: len={len(t)} gone={'頁面不存在' in t or len(t) < 20000} title={m.group(1)[:50] if m else ''}")
except Exception as e:
    print(f'DESKTOP {T}: ERR {e}')

# 同實體查找：讀全市掃描池，用目標的地址路段＋坪數找同鍵列
targets = []
for tid in ('20935964', '20817228', '20936483'):
    if tid in S:
        targets.append(S[tid])
pool = []
with open(B + '/台北市_5B.jsonl', encoding='utf-8') as f:
    for line in f:
        line = line.strip()
        if line:
            pool.append(json.loads(line))
print('pool size:', len(pool))
for x in targets:
    addr = x.get('addr') or ''
    m = re.search(r'(.*?(?:段|路|街|巷))', addr)
    road = m.group(1) if m else addr[:8]
    lane = addr  # 含巷弄全址
    print(f"\n=== 同實體查找 {x['id']} 路段={road} 全址={addr} qz={x['qz']} floor={x.get('floor')} price={x['price']}")
    for p in pool:
        pa = (p.get('address') or '') + (p.get('section_name') or '')
        if str(p.get('houseid')) == str(x['id']):
            continue
        if road and road in pa:
            ap = float(p.get('area') or 0)
            pp = float(p.get('price') or 0)
            same_qz = abs(ap - x['qz']) <= 0.6
            print(f"  hit id={p.get('houseid')} 價={pp} area(使用坪)={ap} qz近={same_qz} floor={p.get('floor','')} shape={p.get('shape_name','')} 標={p.get('title','')[:34]!r} addr={pa[:36]}")
