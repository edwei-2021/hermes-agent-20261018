# 任務3 正常銷售土地 報告產生器（讀 scan_land_1104/<市>.jsonl → ~/HousePurchase/正常銷售土地-<市>-<date>.md）
# 格式對齊 2026-10-30 版：每區 總價最低前10（總價|面積|單價）＋ 單價最低前10（單價|總價|面積）；單價一律 總價÷面積 重算
import json, os, sys, collections

D = lambda p: os.path.expanduser(p)
SRC = D('~/Task3/data/scan_land_1104')

def wan(x):
    return f'{x:,.0f}' if x >= 1000 else f'{x:,.0f}' if x == int(x) else f'{x:,.1f}'

def main(city, date):
    rows = [json.loads(l) for l in open(f'{SRC}/{city}.jsonl')]
    by = collections.defaultdict(list)
    for r in rows:
        if r['price'] <= 0 or r['ping'] <= 0: continue
        r['unit'] = round(r['price'] / r['ping'], 3)
        by[r['dist']].append(r)
    out = [f'# 正常銷售土地（非法拍）— {city} — {date}', '',
           '來源：591 土地網（land.591.com.tw）｜全市在售土地全量收集（全市分頁，非逐區篩選）',
           '規則：各行政區「總價最低前10」＋「每坪單價最低前10」；單價一律以 總價÷面積 重算（萬/坪）', '']
    for dist in sorted(by, key=lambda d: (-len(by[d]), d)):
        rs = by[dist]
        out += ['', f'## {dist}（收集 {len(rs)} 筆）', '', '**總價最低前 10**', '',
                '| # | 總價(萬) | 面積(坪) | 單價(萬/坪) | 標題 | 連結 |', '|---|---|---|---|---|---|']
        for i, r in enumerate(sorted(rs, key=lambda x: x['price'])[:10], 1):
            out.append(f'| {i} | {wan(r["price"])} | {r["ping"]:,.1f} | {r["unit"]} | {r["title"]} | {r["url"]} |')
        out += ['', '**每坪單價最低前 10**', '',
                '| # | 單價(萬/坪) | 總價(萬) | 面積(坪) | 標題 | 連結 |', '|---|---|---|---|---|---|']
        for i, r in enumerate(sorted(rs, key=lambda x: x['unit'])[:10], 1):
            out.append(f'| {i} | {r["unit"]} | {wan(r["price"])} | {r["ping"]:,.1f} | {r["title"]} | {r["url"]} |')
    path = D(f'~/HousePurchase/正常銷售土地-{city}-{date}.md')
    open(path, 'w').write('\n'.join(out) + '\n')
    print(path, len(rows), 'rows', len(by), 'districts')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
