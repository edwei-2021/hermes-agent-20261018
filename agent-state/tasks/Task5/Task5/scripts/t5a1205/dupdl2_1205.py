# 下架件 106 → 同物件重複刊登：粗篩(區+坪±2%+價±6%) → 抓詳情 zAddress 核對路段巷
import json, os, re, time, requests
from collections import defaultdict
B = os.path.expanduser('~/Task5/data/t5a1205')
pool = json.load(open(f'{B}/bff_pool_1205.json'))
old = json.load(open(os.path.expanduser('~/Task5/data/t5a/redo1120_final.json')))
final = json.load(open(f'{B}/final_1205.json'))
Aids = set(str(s['id']) for s in final['A'])
Bids = set(str(s['id']) for s in final['B'])
CF = f'{B}/dupdl_cands.json'

recs = {}
for g in ('A', 'B', 'B_cut'):
    for x in old.get(g) or []:
        recs[str(x.get('id'))] = dict(x, grp=g)
dl = [g for g in final['gone'] if '下架' in g['status'] or '刪除' in g['status']]

if os.path.exists(CF):
    cands = json.load(open(CF))
else:
    bysec = defaultdict(list)
    for it in pool:
        a = float(it.get('area') or 0); p = float(it.get('price') or 0)
        if 5 < a < 200 and p > 100:
            bysec[str(it.get('section_name') or '')].append(it)
    cands = []
    seen = set()
    for g in dl:
        i = str(g['id'])
        x = recs.get(i) or {}
        qz = g.get('qz') or x.get('qz') or 0
        pr = g.get('price') or 0
        sec = (x.get('sec') or g.get('sec') or '').strip()
        addr = str(x.get('addr') or g.get('addr') or '').strip()
        if not (qz and pr and sec):
            continue
        for it in bysec.get(sec, []):
            hid = str(it['houseid'])
            if hid == i or hid in seen:
                continue
            a = float(it['area']); p = float(it['price'])
            if abs(a - qz) / qz <= 0.02 and abs(p - pr) / pr <= 0.06:
                seen.add(hid)
                cands.append({'old': i, 'status': g['status'], 'sec': sec, 'addr': addr,
                              'qz': qz, 'pr': pr, 'new': hid, 'narea': a, 'nprice': p})
    print('粗篩候選', len(cands), '（來自', len(set(c['old'] for c in cands)), '/106 下架件）', flush=True)
    json.dump(cands, open(CF, 'w'), ensure_ascii=False, indent=1)

H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/129.0 Safari/537.36',
     'Referer': 'https://sale.591.com.tw/'}
done = [c for c in cands if c.get('naddr') is not None]
todo = [c for c in cands if c.get('naddr') is None]
for n, c in enumerate(todo, 1):
    c['naddr'] = ''
    try:
        j = requests.get('https://bff-house.591.com.tw/v1/web/sale/detail', params={'id': c['new']}, headers=H, timeout=20).json()
        g2 = (j.get('info') or {}).get('2') or {}
        c['naddr'] = ((g2.get('zAddress') or {}).get('value')) or ''
        c['nfloor'] = ((g2.get('Floor') or {}).get('value')) or ''
        c['ncomm'] = re.sub(r'<[^>]+>', '', ((g2.get('Community') or {}).get('value')) or '')
    except Exception as e:
        c['naddr'] = f'ERR {str(e)[:40]}'
    if n % 20 == 0:
        json.dump(cands, open(CF, 'w'), ensure_ascii=False, indent=1)
        print(f'{n}/{len(todo)}', flush=True)
    time.sleep(0.4)
json.dump(cands, open(CF, 'w'), ensure_ascii=False, indent=1)

def road_prefix(s):
    m = re.match(r'(.+?[路街])', str(s or ''))
    return m.group(1) if m else str(s or '')[:4]

print('\n=== 路段比對 ===')
hits = 0
for c in cands:
    same = c['naddr'] and (road_prefix(c['addr']) and road_prefix(c['addr']) in road_prefix(c['naddr']) or road_prefix(c['naddr']) in road_prefix(c['addr']))
    if same:
        hits += 1
        tag = 'A章' if c['new'] in Aids else ('B章' if c['new'] in Bids else '未入選')
        print(f"[{c['old']}] {c['sec']} {c['addr']} {c['qz']}坪 {c['pr']}萬（{c['status']}）\n"
              f"   → [{c['new']}] {c['naddr']} {c.get('nfloor','')} {c['narea']}坪 {c['nprice']}萬 {c.get('ncomm','')}  本輪{tag}")
print(f'\n路段相同確認 {hits} 組 / 候選 {len(cands)}')
print('DUPDL2_DONE')
