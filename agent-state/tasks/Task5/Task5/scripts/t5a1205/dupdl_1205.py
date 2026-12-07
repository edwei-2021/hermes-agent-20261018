# 下架件 106 → 池中找同物件重複刊登（行政區+段街+坪數±2%+總價±6%），命中者再抓詳情核對
import json, os, re, time, requests
from collections import defaultdict
B = os.path.expanduser('~/Task5/data/t5a1205')
pool = json.load(open(f'{B}/bff_pool_1205.json'))
old = json.load(open(os.path.expanduser('~/Task5/data/t5a/redo1120_final.json')))
final = json.load(open(f'{B}/final_1205.json'))
Aids = set(str(s['id']) for s in final['A'])
Bids = set(str(s['id']) for s in final['B'])

def norm_street(s):
    s = re.sub(r'(巷|弄).*', '', str(s or '')).strip()
    return s

# 索引：(行政區, 路段前綴, 坪數桶0.5) -> items
idx = defaultdict(list)
for it in pool:
    a = float(it.get('area') or 0)
    if not (5 < a < 200):
        continue
    k = (str(it.get('section_name') or ''), norm_street(it.get('street_name')))
    idx[k].append(it)

recs = {}
for g in ('A', 'B', 'B_cut'):
    for x in old.get(g) or []:
        recs[str(x.get('id'))] = dict(x, grp=g)
dl = [g for g in final['gone'] if '下架' in g['status'] or '刪除' in g['status']]
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36',
     'Referer': 'https://sale.591.com.tw/'}
cands = []
for g in dl:
    i = str(g['id'])
    x = recs.get(i) or {}
    qz = g.get('qz') or x.get('qz') or 0
    pr = g.get('price') or 0
    sec = (x.get('sec') or g.get('sec') or '').strip()
    addr = str(x.get('addr') or g.get('addr') or '').strip()
    if not (qz and pr and sec and addr):
        continue
    gkey = (sec, norm_street(addr))
    for it in idx.get(gkey, []):
        if str(it['houseid']) == i:
            continue
        a = float(it.get('area') or 0); p = float(it.get('price') or 0)
        if abs(a - qz) / qz <= 0.02 and p and abs(p - pr) / pr <= 0.06:
            cands.append({'old': i, 'g': g['status'], 'sec': gsec, 'addr': addr, 'qz': qz, 'pr': pr,
                          'new': str(it['houseid']), 'nsec': it.get('section_name'), 'nst': it.get('street_name'),
                          'narea': a, 'nprice': p, 'nfloor': None, 'naddr': None})
print('指紋命中候選', len(cands), '件（涉及', len(set(c['old'] for c in cands)), '/ 106 下架件）')

# 抓詳情核對地址/樓層
for c in cands:
    try:
        j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail', params={'id': c['new']}, headers=H, timeout=20).json()
        inf = j.get('info') or {}
        g2 = inf.get('2') or {}
        c['naddr'] = ((g2.get('zAddress') or {}).get('value'))
        c['nfloor'] = ((g2.get('Floor') or {}).get('value'))
    except Exception as e:
        c['err'] = str(e)[:50]
    time.sleep(0.4)
for c in cands:
    tag = 'A章' if c['new'] in Aids else ('B章' if c['new'] in Bids else '未入選')
    print(f"[{c['old']}] {c['sec']} {c['addr']} {c['qz']}坪 {c['pr']}萬（{c['g']}）\n"
          f"   → 新掛 [{c['new']}] {c['nsec']}{c['nst']} {c['narea']}坪 {c['nprice']}萬  addr={c['naddr']} floor={c['nfloor']}  本輪{tag}")
json.dump(cands, open(f'{B}/dup_of_delisted_1205.json', 'w'), ensure_ascii=False, indent=1)
print('DUPDL_DONE')
