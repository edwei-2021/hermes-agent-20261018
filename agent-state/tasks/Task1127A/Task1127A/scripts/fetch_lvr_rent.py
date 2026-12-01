# 1127A 對照源 實價登錄租賃：12季 台北a檔 9區 ≤10坪(公寓/套房) → 門牌庫定位 → 3km（掛牌租金實價對照）
import sys, os, json, time, re, zipfile, csv, io
sys.path.insert(0, os.path.expanduser('~/Task1127A/scripts'))
from t1127lib import *
SEASONS = ['112S4', '113S1', '113S2', '113S3', '113S4', '114S1', '114S2', '114S3', '114S4', '115S1', '115S2', '115S3']
CUT = '1140101'
DISTSET = set(DISTRICTS)
door_idx()  # 預載門牌庫索引

def rows_from(z, name):
    try:
        raw = z.read(name)
    except KeyError:
        return []
    return list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig', 'replace'))))

def geo_fast(addr):
    g = geo_door(addr)
    if g:
        return g
    return geo_osm(addr)

out = []
seen = 0
for season in SEASONS:
    zp = f'/mnt/d/h-data/lvr-cache/season/{season}.zip'
    if not os.path.exists(zp):
        continue
    z = zipfile.ZipFile(zp)
    for r0 in rows_from(z, 'a_lvr_land_c.csv'):
        dist_name = N(r0.get('鄉鎮市區'))
        if dist_name not in DISTSET:
            continue
        area = r0.get('建物總面積平方公尺') or ''
        try:
            pg = float(area) / 3.305785
        except Exception:
            continue
        if pg > 10.5:
            continue
        ftype = N(r0.get('建物型態'))
        # Ed 11-29：納入電梯大樓套房——以官方「出租型態」欄為準（獨立/分租套房；分租雅房、整棟、分層排除）；欄缺時退回舊啟發式
        lease_type = N(r0.get('出租型態'))
        if lease_type:
            if lease_type not in ('獨立套房', '分租套房'):
                continue
        elif not (('套房' in ftype) or ('公寓' in ftype) or ('含套房' in N(r0.get('備註')))):
            continue
        addr = N(r0.get('土地位置建物門牌'))
        if '車位' in N(r0.get('交易標的')):
            continue
        seen += 1
        g = geo_fast(addr)
        if not g:
            continue
        dm, ok = in3k(g[0], g[1])
        if not ok:
            continue
        try:
            rent = int(r0['總額元'])
        except Exception:
            continue
        day = re.sub(r'\D', '', r0.get('租賃年月日') or '')
        out.append({'案號': season + '-' + r0.get('編號', ''), '日': r0.get('租賃年月日'), '地址': addr,
                    '月租': rent, '坪': round(pg, 2), '每坪': round(rent / pg) if pg else None,
                    '型態': ftype, '出租型態': lease_type, '層': f"{r0.get('租賃層次', '')}/{r0.get('總樓層數', '')}",
                    '備註': N(r0.get('備註'))[:40], '距離m': dm, '定位': g[2], '近期': day >= CUT})
    print(season, 'cum', len(out), flush=True)
out.sort(key=lambda x: x['距離m'])
save_json(out, D + 'lvr_rent.json')
print('LVR租賃 ≤10坪套房型 3km內:', len(out), '(候選', seen, ')')
