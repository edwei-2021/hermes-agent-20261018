import zipfile, re, json, os, csv, io, math, unicodedata

CENTER = (24.8157103, 120.9695974)
SEASONS = ['112S1','112S2','112S3','113S1','113S2','113S3','114S1','114S2','114S3','115S1','115S2','115S3']
SEASON_DIR = '/mnt/d/h-data/lvr-cache/season'
MIN_M2 = 15 * 3.305785
CUTOFF = (2023, 12, 12)

ROAD_GEO = json.load(open('/home/kevin/Task1212/data/road_geo.json'))

def road_lane(addr):
    a = re.sub(r'^新竹市?|^北區|^東區|^香山區|^新竹', '', addr)
    m = re.match(r'(.+?(?:路|街|道|段|坡|間|平))(?:之\d+)?(?:([0-9一二三四五六七八九十]+)巷)?', a)
    if not m: return None, None
    road = m.group(1)
    lane = (m.group(2)+'巷') if m.group(2) else ''
    return road, road + lane

def dist_of(addr):
    road, lane = road_lane(addr)
    if not road: return None
    for k in (lane, road):
        if k in ROAD_GEO: return ROAD_GEO[k]['d_m']
    return None

def fnum(s):
    s = unicodedata.normalize('NFKC', (s or '').strip())
    try: return float(s)
    except ValueError: return 0.0

def parse_date(s):
    m = re.match(r'(\d{3})(\d{2})(\d{2})', unicodedata.normalize('NFKC', s or '').strip())
    if not m: return None
    return (int(m.group(1))+1911, int(m.group(2)), int(m.group(3)))

def rows_of(zp, suffix):
    z = zipfile.ZipFile(zp)
    for nm in z.namelist():
        if not (nm.startswith('o_') and nm.endswith(suffix)): continue
        with z.open(nm) as fh:
            f = io.TextIOWrapper(fh, encoding='utf-8', errors='replace')
            rd = csv.reader(f)
            try: hdr = next(rd)
            except StopIteration: continue
            hdr = [h.lstrip('\ufeff') for h in hdr]
            if '土地位置建物門牌' not in hdr: continue
            col = {h: i for i, h in enumerate(hdr)}
            for r in rd:
                if len(r) > col['土地位置建物門牌']:
                    yield r, col

sale, rent = [], []
for s in SEASONS:
    zp = f'{SEASON_DIR}/{s}.zip'
    if not os.path.exists(zp): print('缺', s); continue
    for r, col in rows_of(zp, '_land_a.csv'):
        addr = r[col['土地位置建物門牌']].strip()
        form = r[col['建物型態']] if len(r) > col['建物型態'] else ''
        if not form.startswith('公寓'): continue
        d = dist_of(addr)
        if d is None or d > 1150: continue
        dt = parse_date(r[col['交易年月日']])
        if dt is None or dt < CUTOFF: continue
        am = fnum(r[col['建物移轉總面積平方公尺']])
        if am < MIN_M2: continue
        sale.append({'季': s, '地址': addr, '距離m': d,
                     '日期': f'{dt[0]}-{dt[1]:02d}-{dt[2]:02d}',
                     '總價萬': round(fnum(r[col['總價元']])/1e4, 1),
                     '坪': round(am/3.305785, 1),
                     '每坪萬': round(fnum(r[col['單價元平方公尺']])*3.305785/1e4, 1),
                     '樓層': r[col['移轉層次']], '總樓': r[col['總樓層數']],
                     '電梯': r[col['電梯']] if len(r) > col['電梯'] else '',
                     '建材': r[col['主要建材']],
                     '完成': r[col['建築完成年月']],
                     '房廳衛': '{}房{}廳{}衛'.format(r[col['建物現況格局-房']], r[col['建物現況格局-廳']], r[col['建物現況格局-衛']]),
                     '案號': r[col['編號']] if len(r) > col['編號'] else ''})
    for r, col in rows_of(zp, '_land_c.csv'):
        addr = r[col['土地位置建物門牌']].strip()
        form = r[col['建物型態']] if len(r) > col['建物型態'] else ''
        if not form.startswith('公寓'): continue
        d = dist_of(addr)
        if d is None or d > 1150: continue
        dt = parse_date(r[col['租賃年月日']])
        if dt is None or dt < CUTOFF: continue
        am = fnum(r[col['建物總面積平方公尺']])
        if am < MIN_M2: continue
        rent.append({'季': s, '地址': addr, '距離m': d,
                     '日期': f'{dt[0]}-{dt[1]:02d}-{dt[2]:02d}',
                     '月租元': round(fnum(r[col['總額元']])),
                     '坪': round(am/3.305785, 1),
                     '每坪元': round(fnum(r[col['單價元平方公尺']])*3.305785),
                     '樓層': r[col['租賃層次']], '總樓': r[col['總樓層數']],
                     '電梯': r[col['有無電梯']] if len(r) > col['有無電梯'] else '',
                     '出租型態': r[col['出租型態']] if len(r) > col['出租型態'] else '',
                     '房廳衛': '{}房{}廳{}衛'.format(r[col['建物現況格局-房']], r[col['建物現況格局-廳']], r[col['建物現況格局-衛']]),
                     '案號': r[col['編號']] if len(r) > col['編號'] else ''})

def dedupe(rows, keyf):
    seen, out = set(), []
    for x in sorted(rows, key=lambda r: (r['地址'], r['日期'])):
        k = keyf(x)
        if k in seen: continue
        seen.add(k); out.append(x)
    return out

sale = dedupe(sale, lambda x: (x['地址'], x['日期'], x['總價萬']))
rent = dedupe(rent, lambda x: (x['地址'], x['日期'], x['月租元']))
json.dump(sale, open('/home/kevin/Task1212/data/lvr_sale.json','w'), ensure_ascii=False, indent=1)
json.dump(rent, open('/home/kevin/Task1212/data/lvr_rent.json','w'), ensure_ascii=False, indent=1)
print('實登公寓出售(3年、≥15坪、1150m內):', len(sale))
print('實登公寓租賃(同期口徑):', len(rent))
print('水田街 出售件:', sum(1 for x in sale if '水田街' in x['地址']))
