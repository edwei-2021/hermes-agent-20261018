# 任務3 正常銷售房屋報告產生器（正典格式＝10-30 版；已修正舊版單價榜總價/坪數欄錯置）
# 用法: python3 house_report.py <城市> [日期]
# 輸入: ~/Task3/data/scan_1103/<城市>.jsonl（house_scan_1103.py 產出）
# 輸出: ~/HousePurchase/正常銷售房屋-<城市>-<date>.md
import json, os, sys, datetime

OUT = os.path.expanduser('~/Task3/data/scan_1103')
DST = os.path.expanduser('~/HousePurchase')
city = sys.argv[1]
date = sys.argv[2] if len(sys.argv) > 2 else datetime.date.today().isoformat()

rows, seen = [], set()
for ln in open(f'{OUT}/{city}.jsonl'):
    r = json.loads(ln)
    if r['houseid'] in seen: continue
    seen.add(r['houseid'])
    p, a = r.get('price'), r.get('area')
    if not p or not a or p <= 0 or a <= 0: continue
    r['_unit'] = round(p / a, 2)
    rows.append(r)

by = {}
for r in rows:
    by.setdefault(r.get('section_name') or '(未標區)', []).append(r)

L = [f'# 正常銷售房屋（非法拍）— {city} — {date}', '',
     '來源：591 房屋新屋網（sale.591.com.tw）｜無帳號直接抓取',
     '規則：各行政區「總價最低前10」＋「每坪單價最低前10」；單價＝總價÷權狀坪數；Ⓟ＝含車位價（單價含車位，參考值）',
     '收集範圍：總價 3000 萬以下各價格帶全數（中古屋，排除新建案/廣告）；單價榜以已收集物件為比較基礎',
     f'掃描日：{date}｜全市共收集 {len(rows)} 筆、{len(by)} 個行政區', '']

def name(r):
    c = (r.get('community_name') or '').strip()
    if c: return c
    st = (r.get('street_name') or r.get('address') or '').strip()
    return f"{r.get('section_name','')}{st}"[:18] if st else (r.get('title') or '')[:18]

def cell(r, col):
    cp = r.get('has_carport') == 1
    if col == 'price': return f"{r['price']:,.0f}" + ('Ⓟ' if cp else '')
    if col == 'area':  return f"{r['area']:.2f}"
    if col == 'unit':  return f"{r['_unit']:.2f}" + ('Ⓟ' if cp else '')
    return ''

age = lambda r: (f"{r['houseage']}年" if r.get('houseage') not in (None, '', 0) else '-')
typ = lambda r: r.get('shape_name') or '-'
room = lambda r: r.get('room') or '-'
url = lambda r: f"https://sale.591.com.tw/home/house/detail/2/{r['houseid']}.html"

for dist in sorted(by, key=lambda d: (-len(by[d]), d)):
    sub = by[dist]
    L += [f'## {dist}（收集 {len(sub)} 筆）', '', '**總價最低前 10**', '',
          '| # | 總價(萬) | 權狀坪 | 單價(萬/坪) | 類型 | 格局 | 屋齡 | 樓層 | 物件 | 連結 |',
          '|---|---|---|---|---|---|---|---|---|---|']
    for i, r in enumerate(sorted(sub, key=lambda x: x['price'])[:10], 1):
        L.append(f"| {i} | {cell(r,'price')} | {cell(r,'area')} | {cell(r,'unit')} | {typ(r)} | {room(r)} | {age(r)} | {r.get('floor') or '-'} | {name(r)} | {url(r)} |")
    L += ['', '**每坪單價最低前 10**', '',
          '| # | 單價(萬/坪) | 總價(萬) | 權狀坪 | 類型 | 格局 | 屋齡 | 樓層 | 物件 | 連結 |',
          '|---|---|---|---|---|---|---|---|---|---|']
    for i, r in enumerate(sorted(sub, key=lambda x: x['_unit'])[:10], 1):
        L.append(f"| {i} | {cell(r,'unit')} | {cell(r,'price')} | {cell(r,'area')} | {typ(r)} | {room(r)} | {age(r)} | {r.get('floor') or '-'} | {name(r)} | {url(r)} |")
    L.append('')

path = f'{DST}/正常銷售房屋-{city}-{date}.md'
open(path, 'w', encoding='utf-8').write('\n'.join(L))
print('WROTE', path, len(rows), 'rows,', len(by), 'districts')
