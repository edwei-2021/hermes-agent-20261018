# 嘉義縣市 實價 pkl：買賣(i+q 各季 i/q_lvr_land_a.csv)→lvr_sale_cy.pkl；租賃(…_c.csv)→lvr_rent_cy2.pkl
import csv, glob, os, re, pickle, collections

CSVDIR = os.path.expanduser('~/.hermes/cache/lvr/csv')
PSM = 3.3057855
FW = str.maketrans('０１２３４５６７８９', '0123456789')
QTR = {'112S4': '2023Q4', '113S1': '2024Q1', '113S2': '2024Q2', '113S3': '2024Q3', '113S4': '2024Q4',
       '114S1': '2025Q1', '114S2': '2025Q2', '114S3': '2025Q3', '114S4': '2025Q4',
       '115S1': '2026Q1', '115S2': '2026Q2', '115S3': '2026Q3'}

def load(path):
    with open(path, encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

def roc_date(s):
    s = (s or '').translate(FW).replace('/', '').replace('-', '')
    m = re.match(r'^(\d{3})(\d{2})(\d{2})$', s)
    if not m: return None
    y, mo, d = int(m.group(1)) + 1911, int(m.group(2)), int(m.group(3))
    if not (1 <= mo <= 12 and 1 <= d <= 31): return None
    return f'{y}-{mo:02d}-{d:02d}'

def roc_year(s):
    s = (s or '').translate(FW).replace('/', '').replace('-', '')
    m = re.match(r'^(\d{3})', s)
    return int(m.group(1)) + 1911 if m else None

def roadbase(addr, dist):
    a = (addr or '').translate(FW)
    a = re.sub(r'^(嘉義市|嘉義縣)', '', a)
    if dist and a.startswith(dist): a = a[len(dist):]
    m = re.match(r'(.+?(?:路|街|道|區|段|大道))(?=\d|$)', a)
    if not m: return ''
    rb = m.group(1)
    rb = re.sub(r'\d+巷$', '', rb)
    return rb

# ---- 買賣 ----
bld = []
for q in sorted(glob.glob(CSVDIR + '/*/')):
    key = os.path.basename(q.rstrip('/'))
    for letter, city in (('i', '嘉義市'), ('q', '嘉義縣')):
        p = f'{q}{letter}_lvr_land_a.csv'
        if not os.path.exists(p): continue
        for r in load(p):
            d = r.get('交易標的', '')
            if not d.startswith('房地'): continue
            r['_q'] = QTR.get(key, key)
            r['_city'] = city
            r['_dist'] = r.get('鄉鎮市區', '')
            r['_date'] = roc_date(r.get('交易年月日', ''))
            r['_road'] = roadbase(r.get('土地位置建物門牌', ''), r['_dist'])
            try:
                tot = float(r['總價元']); park = float(r.get('車位總價元') or 0)
                area = float(r['建物移轉總面積平方公尺'] or 0); parea = float(r.get('車位移轉總面積平方公尺') or 0)
                a = area - parea if area - parea > 0 else area
                r['_ping'] = round(area / PSM, 1)
                r['_unit'] = round((tot - park) / a * PSM / 10000, 2) if a > 0 else None
                r['_yr'] = roc_year(r.get('建築完成年月', ''))
                bld.append(r)
            except (ValueError, KeyError, ZeroDivisionError):
                continue
print('買賣房地筆數', len(bld), collections.Counter(r['_city'] for r in bld))
pickle.dump(bld, open(os.path.expanduser('~/.hermes/cache/lvr/lvr_sale_cy.pkl'), 'wb'))

# ---- 租賃 ----
rows = []
for q in sorted(glob.glob(CSVDIR + '/*/')):
    season = os.path.basename(q.rstrip('/'))
    for letter, city in (('i', '嘉義市'), ('q', '嘉義縣')):
        p = f'{q}{letter}_lvr_land_c.csv'
        if not os.path.exists(p): continue
        for r in load(p):
            d = (r.get('租賃年月日') or '').strip()
            if not re.match(r'^\d{6,7}$', d): continue
            y, mo, day = int(d[:3]) + 1911, int(d[3:5]), int(d[5:7])
            if not (1 <= mo <= 12 and 1 <= day <= 31): continue
            addr = (r.get('土地位置建物門牌') or '').strip()
            a = re.sub(r'^(嘉義市|嘉義縣)', '', addr.translate(FW))
            m = re.match(r'^(.{2,4}?[市鄉區])', a)
            dist = m.group(1) if m else city
            road = roadbase(addr, dist)
            try:
                area = float(r.get('建物總面積平方公尺') or 0)
                rent = float(r.get('總額元') or 0)
                park = float(r.get('車位總額元') or 0)
            except ValueError: continue
            if rent <= 0 or area <= 0: continue
            yr = (r.get('建築完成年月') or '').strip()
            rows.append({'dist': dist, 'city': city, 'date': f'{y}-{mo:02d}-{day:02d}', 'addr': addr,
                         'road': road, 'ping': round(area / PSM, 1), 'rent': int(rent - park),
                         'park': int(park), 'type': (r.get('建物型態') or '').split('(')[0],
                         'kind': (r.get('出租型態') or '').strip(),
                         'serv': (r.get('租賃住宅服務') or '').strip(),
                         'rooms': r.get('建物現況格局-房') or '',
                         'byr': int(yr[:3]) + 1911 if re.match(r'^\d{6,7}$', yr) else None,
                         'season': season})
print('租賃筆數', len(rows), collections.Counter(x['dist'] for x in rows).most_common(6))
pickle.dump(rows, open(os.path.expanduser('~/.hermes/cache/lvr/lvr_rent_cy2.pkl'), 'wb'))
print('saved lvr_sale_cy.pkl / lvr_rent_cy2.pkl')
