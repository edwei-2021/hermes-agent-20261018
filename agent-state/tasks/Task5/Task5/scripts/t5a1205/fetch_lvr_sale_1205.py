# 5A-1205 實價橋接源：LVR 出售 12季 a檔 六區住宅 → 門牌定位 → lvr_sale_1205.json
import sys, os, json, re, zipfile, csv, io
sys.path.insert(0, os.path.expanduser('~/Task1127A/scripts'))
from t1127lib import door_idx, geo_door, geo_osm

B = os.path.expanduser('~/Task5/data/t5a1205')
SEASONS = ['112S4', '113S1', '113S2', '113S3', '113S4', '114S1', '114S2', '114S3', '114S4', '115S1', '115S2', '115S3']
CUT = '1131201'  # 近2年
DISTS = {'中正區', '大同區', '中山區', '松山區', '大安區', '信義區'}
door_idx()

def N(s):
    return str(s or '').strip()

def norm(addr):
    import unicodedata
    s = unicodedata.normalize('NFKC', str(addr or '')).strip()
    s = s.replace('臺', '台')
    # 去掉門牌後的樓層/之字尾巴：保留到「X號」
    m = re.match(r'(.*?\d+號(?:之\d+)?)', s)
    if m:
        s = m.group(1)
    if not s.startswith('台北市'):
        s = '台北市' + s
    return s

def geo_fast(addr):
    a = norm(addr)
    g = geo_door(a)
    if g:
        return g
    return geo_osm(a)

out = []
miss = 0
for season in SEASONS:
    zp = f'/mnt/d/h-data/lvr-cache/season/{season}.zip'
    if not os.path.exists(zp):
        continue
    z = zipfile.ZipFile(zp)
    for part in ('a', 'b', 'c'):
        name = f'a_lvr_land_{part}.csv'
        try:
            raw = z.read(name)
        except KeyError:
            continue
        for r0 in csv.DictReader(io.StringIO(raw.decode('utf-8-sig', 'replace'))):
            dn = N(r0.get('鄉鎮市區'))
            if dn not in DISTS:
                continue
            if '車位' in N(r0.get('交易標的')):
                continue
            ftype = N(r0.get('建物型態'))
            if not any(k in ftype for k in ('公寓', '大樓', '華廈', '透天', '住宅', '公寓')):
                continue
            sqm = N(r0.get('建物移轉總面積平方公尺'))
            try:
                pg = float(sqm) / 3.305785
            except Exception:
                continue
            if pg < 5 or pg > 80:
                continue
            addr = N(r0.get('土地位置建物門牌'))
            g = geo_fast(addr)
            if not g:
                miss += 1
                continue
            try:
                tot = int(r0['總價元'])
            except Exception:
                continue
            up = int(N(r0.get('單價元平方公尺')) or 0)
            day = re.sub(r'\D', '', N(r0.get('交易年月日')))
            if day < CUT:
                continue
            out.append({'case': season + part + '-' + N(r0.get('編號')), 'day': day, 'sec': dn,
                        'addr': addr, 'wan': round(tot / 10000, 1), 'ping': round(pg, 2),
                        'upw': (round(tot / 10000 / pg, 1) if (pg and tot) else round(up * 3.305785 / 10000, 1)),
                        'ftype': ftype, 'elev': N(r0.get('電梯')),
                        'floor': f"{N(r0.get('移轉層次'))}/{N(r0.get('總樓層數'))}",
                        'layout': f"{N(r0.get('建物現況格局-房'))}房{N(r0.get('建物現況格局-廳'))}廳",
                        'lat': round(g[0], 6), 'lng': round(g[1], 6)})
    print(season, 'cum', len(out), flush=True)
json.dump(out, open(B + '/lvr_sale_1205.json', 'w'), ensure_ascii=False)
print('LVR出售 六區 近2年 住宅:', len(out), '定位失敗', miss)
