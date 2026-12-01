# v2：實價欄位正典（土地位置建物門牌/總價元/交易年月日）＋全形數字正規化
import json, csv, io, re, zipfile, os
B = os.path.expanduser('~/Task5/data/t5a')
FW = str.maketrans('０１２３４５６７８９', '0123456789')
gone = json.load(open(B + '/gone26.json'))

def road_core(ad):
    ad = ad.translate(FW).replace('臺北市', '').strip()
    m = re.match(r'([\u4e00-\u9fff]{2,3}區[\u4e00-\u9fff0-9]+?(?:路|街)(?:[一二三四五六七八九]段|\d段)?(?:\d+巷)?)', ad)
    return m.group(1) if m else ''

idx = {}
for s in ['115S1', '115S2', '115S3']:
    z = zipfile.ZipFile(f'/mnt/d/h-data/lvr-cache/season/{s}.zip')
    t = None
    for enc in ('utf-8-sig', 'big5', 'cp950'):
        try:
            t = z.read('a_lvr_land_a.csv').decode(enc)
            break
        except Exception:
            continue
    rows = list(csv.DictReader(io.StringIO(t)))[1:]  # 首資料列為英文說明
    for r in rows:
        ad = r.get('土地位置建物門牌') or ''
        if (r.get('交易標的') or '') == '車位':
            continue
        k = road_core(ad)
        if not k:
            continue
        try:
            tp = int(r.get('總價元') or 0) // 10000
        except Exception:
            tp = 0
        ym = (r.get('交易年月日') or '').strip()
        idx.setdefault(k, []).append((ym, ad.translate(FW), tp,
                                      r.get('建物移轉總面積平方公尺'), r.get('建物型態')))
print('索引路段數:', len(idx), '總筆數:', sum(len(v) for v in idx.values()))
hit = 0
res = []
for g in gone:
    recs = idx.get(g['road'], [])
    if recs:
        hit += 1
    res.append({'id': g['id'], 'road': g['road'], 'price': g['price'],
                'deals': [{'ym': a, 'ad': b, 'tp_wan': c, 'area': d, 'type': e} for a, b, c, d, e in recs]})
    print(f"{g['id']} {g['road']} 掛{g['price']}萬 → {len(recs)} 筆近期成交")
    for a, b, c, d, e in recs[:8]:
        print(f'    {a} {b} {c}萬 {d}㎡ {e}')
print('巷級命中:', hit, '/ 26')
json.dump(res, open(B + '/gone26_deals.json', 'w'), ensure_ascii=False, indent=0)
