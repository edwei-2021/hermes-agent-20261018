import zipfile, re, json, os, csv, io, math

CENTER = (24.8157103, 120.9695974)
SEASONS = ['112S1','112S2','112S3','113S1','113S2','113S3','114S1','114S2','114S3','115S1','115S2','115S3']
SEASON_DIR = '/mnt/d/h-data/lvr-cache/season'
MIN_PING = 15 * 3.305785  # 平方公尺

try:
    ROAD_GEO = json.load(open('/home/kevin/Task1212/data/road_geo.json'))
except FileNotFoundError:
    ROAD_GEO = {}

def road_lane(addr):
    a = re.sub(r'^新竹市?|^北區|^東區|^香山區|^新竹', '', addr)
    m = re.match(r'(.+?(?:路|街|道|段|坡|間|平))(?:之\d+)?(?:([0-9一二三四五六七八九十]+)巷)?', a)
    if not m: return None, None
    road = m.group(1)
    lane = (m.group(2)+'巷') if m.group(2) else ''
    return road, road+lane

def dist_of(addr):
    road, lane = road_lane(addr)
    if not road: return None
    for k in (lane, road):
        if k in ROAD_GEO:
            return ROAD_GEO[k]['d_m']
    return None

def parse_date(s):
    m = re.match(r'(\d{3})(\d{2})(\d{2})', s.strip())
    if not m: return None
    return int(m.group(1)) + 1911, int(m.group(2)), int(m.group(3))

def norm_num(s):
    import unicodedata
    return unicodedata.normalize('NFKC', s.strip())

sale_rows, rent_rows = [], []
for s in SEASONS:
    zp = f'{SEASON_DIR}/{s}.zip'
    if not os.path.exists(zp): print('缺', s); continue
    z = zipfile.ZipFile(zp)
    for nm in z.namelist():
        if not nm.startswith('o_'): continue
        kind = 'sale' if nm.endswith('_land_a.csv') else ('rent' if nm.endswith('_land_c.csv') else None)
        if not kind: continue
        with z.open(nm) as fh:
            f = io.TextIOWrapper(fh, encoding='utf-8', errors='replace')
            rd = csv.reader(f)
            try: hdr = next(rd)
            except StopIteration: continue
            if '土地位置建物門牌' not in hdr:
                # 租賃檔欄名
                if ' lease' not in ','.join(hdr) and ' lease' not in hdr and not any('租賃' in h for h in hdr):
                    print(nm, '欄位不符:', hdr[:12]); continue
            col = {h: i for i, h in enumerate(hdr)}
            ia = col.get('土地位置建物門牌')
            if ia is None:
                print(nm, '無門牌欄:', hdr[:14]); continue
            ib = col.get('建物型態', col.get('房,廳,衛,隔間,電梯', None))
            for r in rd:
                if len(r) <= ia: continue
                addr = r[ia].strip()
                road, lane = road_lane(addr)
                d = dist_of(addr)
                if d is None or d > 1150: continue
                if kind == 'sale':
                    form = r[col['建物型態']] if '建物型態' in col and len(r) > col['建物型態'] else ''
                    if not form.startswith('公寓'): continue
                    area = norm_num(r[col['建物移轉總面積平方公尺']] or '0') if '建物移轉總面積平方公尺' in col else '0'
                    try: am = float(area)
                    except ValueError: am = 0
                    if am < MIN_PING: continue
                    date = parse_date(r[col['交易年月日']] if '交易年月日' in col else '')
                    if date is None or date < (2023, 12, 12): continue
                    price = norm_num(r[col['總價元']] or '0')
                    floor = r[col['移轉層次']] if '移轉層次' in col else ''
                    topf = r[col['總樓層數']] if '總樓層數' in col else ''
                    elv = r[col['電梯']] if '電梯' in col and len(r) > col['電梯'] else ''
                    sale_rows.append({'季': s, '地址': addr, '距離m': d, '日期': ''.join(map(str, date)),
                                      '總價萬': round(float(price)/1e4, 1) if price else None,
                                      '坪': round(am/3.305785, 1), '型態': form, '樓層': floor,
                                      '總樓': topf, '電梯': elv,
                                      '案號': r[col['編號']] if '編號' in col else ''})
                else:
                    # 租賃：建物類型欄 + 租金
                    bt = ''
                    for k in ('建物類型', '建物型態'):
                        if k in col and len(r) > col[k]: bt = r[col[k]]
                    jr = col.get('建物類型', col.get('房、廳、衛、隔間', None))
                    rent_rows.append({'季': s, '地址': addr, '距離m': d, 'raw': r, 'cols': hdr})
                    break
print('sale 公寓件數:', len(sale_rows))
if rent_rows:
    print('rent 前件欄位:', rent_rows[0]['cols'][:20])
json.dump(sale_rows, open('/home/kevin/Task1212/data/lvr_sale_raw.json','w'), ensure_ascii=False)
