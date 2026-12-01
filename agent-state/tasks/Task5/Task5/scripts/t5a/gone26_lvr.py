# 下架26件 × 實價登錄買賣近三季(115S1~S3)成交比對：巷級命中即列出
import json, csv, io, re, zipfile, os
B = os.path.expanduser('~/Task5/data/t5a')
SEASONS = ['115S1', '115S2', '115S3']
gone = json.load(open(B + '/gone26.json'))

def load(season, fname='a_lvr_land_a.csv'):
    z = zipfile.ZipFile(f'/mnt/d/h-data/lvr-cache/season/{season}.zip')
    rows = []
    for enc in ('utf-8-sig', 'big5', 'cp950'):
        try:
            t = z.read(fname).decode(enc)
            rows = list(csv.DictReader(io.StringIO(t)))
            break
        except Exception:
            continue
    return rows

idx = {}  # road_core -> [(成交年月, 地址, 總價, 建坪)]
for s in SEASONS:
    for r0 in load(s):
        ad = (r0.get('地址') or '').strip()
        mo = (r0.get('月份') or '').strip()
        tp = (r0.get('總價[萬]') or r0.get('總價') or '')
        area = (r0.get('建物面積[平方公尺]') or '')
        m = re.match(r'([\u4e00-\u9fff]{2,3}區[\u4e00-\u9fff]+?(?:路|街)(?:[一二三四五六七八九]+段)?(?:\d+巷)?)', ad)
        if m:
            idx.setdefault(m.group(1), []).append((s, mo, ad, tp, area))

hit_total = 0
for g in gone:
    road = g['road']
    recs = idx.get(road, [])
    # 再縮到巷內細地址（原 addr 有弄/號則嘗試前綴比對）
    tag = '無成交紀錄'
    if recs:
        hit_total += 1
        tag = f'{len(recs)} 筆成交'
    print(f"{g['id']} {road} 掛{g['price']}萬 → {tag}")
    for s, mo, ad, tp, area in recs[:6]:
        m2 = (re.search(r'(\d+)號', ad) or re.search(r'(\d+)巷', ad))
        print(f"    {mo} {ad} {tp}萬 {area}㎡")
print('巷級命中件數:', hit_total, '/ 26')
