# 任務5A-4 實價登錄：lvr 12季(112S4~115S3) 台北 → 300m巷段55段＋合江街55巷全巷，門牌級定位算距離
import zipfile, csv, io, json, math, unicodedata, sys, re, collections
sys.path.insert(0, '/home/kevin/Task3/scripts/tsmc5')
from doorlib import parse_addr

CX, CY = 304524.3591944512, 2772197.249342555  # 合江街55巷31號 TM2
CUT = '1121122'  # 3年內（註冊/交易日 >= 2023-11-22）
LANES = json.load(open('/home/kevin/Task5/data/t5a4/lanes300.json', encoding='utf-8'))
LSET = {(x['road'], x['lane'], x['nong']): x['min_m'] for x in LANES}
ROADS = {x['road'] for x in LANES}

def N(s): return unicodedata.normalize('NFKC', (s or '')).replace(' ', '')

# 目標區域門牌索引（中山、目標道路集）
DOOR = {}
LANEMIN = collections.defaultdict(lambda: 1e9)
with open('/mnt/d/h-data/geo/tpe_door_202611.csv', encoding='utf-8-sig', errors='replace') as f:
    r = csv.reader(f); next(r)
    for row in r:
        rk = N(row[4])
        if rk not in ROADS: continue
        try: e = float(row[9]); n = float(row[10])
        except: continue
        dd = math.hypot(e - CX, n - CY)
        lk = (rk, N(row[6]), N(row[7]))
        if dd < LANEMIN[lk]: LANEMIN[lk] = dd
        if dd <= 420:
            DOOR[(rk, N(row[6]), N(row[7]), N(row[8]))] = dd

FLRE = re.compile(r'(樓|層|F|f|之[0-9]+$)')
def strip_floor(hao):
    # 去掉附掛樓層：「15號5樓」→15號；保留「之」
    m = re.match(r'^(\d+(?:之\d+)?號)', hao)
    return m.group(1) if m else hao

def norm_p(p):
    d, road, duan, xiang, nong, hao = p
    xiang = (xiang + '巷') if xiang else ''
    hao = (hao + '號') if hao else ''
    return d, road, duan, xiang, nong, hao

def dist_of(addr):
    p = parse_addr(addr)
    if not p: return None, '?'
    d, road, duan, xiang, nong, hao = norm_p(p)
    rk = road + duan
    lk = (rk, xiang, nong)
    if hao:
        hao2 = strip_floor(hao)
        if (rk, xiang, nong, hao2) in DOOR:
            return DOOR[(rk, xiang, nong, hao2)], '門牌'
        if (rk, xiang, nong, hao) in DOOR:
            return DOOR[(rk, xiang, nong, hao)], '門牌'
    if lk in LANEMIN:
        return LANEMIN[lk], '巷近似'
    return None, '外'

def rows_from(z, name):
    raw = z.read(name)
    txt = raw.decode('utf-8-sig', 'replace')
    rd = csv.DictReader(io.StringIO(txt))
    out = []
    for r0 in rd:
        first = r0.get('鄉鎮市區') or ''
        if first.startswith('The') or not first: continue
        out.append(r0)
    return out

def to_ping(sqm):
    try: return round(float(sqm) / 3.305785, 2)
    except: return None

sale, rent = [], []
for season in ['112S4','113S1','113S2','113S3','113S4','114S1','114S2','114S3','114S4','115S1','115S2','115S3']:
    z = zipfile.ZipFile(f'/mnt/d/h-data/lvr-cache/season/{season}.zip')
    # 買賣
    bmap = {r0['編號']: r0 for r0 in rows_from(z, 'a_lvr_land_a_build.csv')}
    for r0 in rows_from(z, 'a_lvr_land_a.csv'):
        addr = N(r0['土地位置建物門牌'])
        p = parse_addr(addr)
        if not p: continue
        d, road, duan, xiang, nong, hao = norm_p(p)
        if not hao:
            m = re.search(r'(\d+號等共有部分|\d+之\d+號等?共有部分)', addr)
            if m:
                hao = re.match(r'\d+(?:之\d+)?號', m.group(1)).group(0)
        rk = road + duan
        lk = (rk, xiang, nong)
        if lk not in LSET and not (rk == '合江街' and xiang == '55巷'): continue
        dd, lvl = dist_of(addr)
        if dd is None: dd, lvl = LSET.get(lk, 999), '巷近似'
        if dd > 300 and not (rk == '合江街' and xiang == '55巷'): continue
        b = bmap.get(r0['編號'], {})
        sale.append({'季': season, '案號': r0['編號'], '日': r0['交易年月日'], '標的': r0['交易標的'],
                     '地址': r0['土地位置建物門牌'], '距離m': round(dd), '定位': lvl,
                     '建物型態': r0['建物型態'], '層': f"{r0['移轉層次']}/{r0['總樓層數']}",
                     '總價萬': round(int(r0['總價元'])/10000, 1) if (r0['總價元'] or '').isdigit() else None,
                '單價萬每坪': round(float(r0['單價元平方公尺'])/3.305785/10000, 2) if (r0['單價元平方公尺'] or '').strip() else None,
                     '建坪': to_ping(r0['建物移轉總面積平方公尺']), '土地坪': to_ping(r0['土地移轉總面積平方公尺']),
                     '格局': f"{r0['建物現況格局-房']}房{r0['建物現況格局-廳']}廳{r0['建物現況格局-衛']}衛",
                     '建材': r0['主要建材'], '完成年月': r0['建築完成年月'], '屋齡': b.get('屋齡',''),
                     '電梯': r0.get('電梯',''), '車位': (r0['車位類別'] or '') + (f"(車位總價{round(int(r0['車位總價元'])/10000,0)}萬)" if r0['車位總價元'] else ''),
                     '備註': r0['備註'], '使用分區': r0['都市土地使用分區'], '移轉情形': b.get('移轉情形','')})
    # 租賃
    rbmap = {r0['編號']: r0 for r0 in rows_from(z, 'a_lvr_land_c_build.csv')}
    for r0 in rows_from(z, 'a_lvr_land_c.csv'):
        addr = N(r0['土地位置建物門牌'])
        p = parse_addr(addr)
        if not p: continue
        d, road, duan, xiang, nong, hao = norm_p(p)
        rk = road + duan
        lk = (rk, xiang, nong)
        if lk not in LSET and not (rk == '合江街' and xiang == '55巷'): continue
        dd, lvl = dist_of(addr)
        if dd is None: dd, lvl = LSET.get(lk, 999), '巷近似'
        if dd > 300 and not (rk == '合江街' and xiang == '55巷'): continue
        b = rbmap.get(r0['編號'], {})
        rent.append({'季': season, '案號': r0['編號'], '日': r0['租賃年月日'], '地址': r0['土地位置建物門牌'],
                     '距離m': round(dd), '定位': lvl, '建物型態': r0['建物型態'], '層': f"{r0['租賃層次']}/{r0['總樓層數']}",
                     '月租元': int(r0['總額元']), '單價': r0['單價元平方公尺'], '坪': to_ping(r0['建物總面積平方公尺']),
                     '格局': f"{r0['建物現況格局-房']}房{r0['建物現況格局-廳']}廳{r0['建物現況格局-衛']}衛",
                     '出租型態': r0['出租型態'], '租賃期間': r0['租賃期間'], '完成年月': r0['建築完成年月'], '屋齡': b.get('屋齡',''),
                     '電梯': r0.get('有無電梯',''), '備註': r0['備註']})

def dkey(x):  # 日期排序鍵：民國日期(1150902)→西元字串
    s = re.sub(r'\D', '', x['日'] or '')
    if len(s) >= 7:
        return f"{int(s[:-4])+1911:04d}-{s[-4:-2]}-{s[-2:]}"
    return x['日']

for L, f in ((sale, '/home/kevin/Task5/data/t5a4/lvr_sale.json'), (rent, '/home/kevin/Task5/data/t5a4/lvr_rent.json')):
    for x in L:
        x['日'] = dkey(x)
        if x['日'] < '2023-11-22': x['_old'] = 1
    keep = [x for x in L if not x.pop('_old', 0)]
    keep.sort(key=lambda x: x['日'], reverse=True)
    json.dump(keep, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f, len(keep))
h55s = [x for x in sale if '合江街55巷' in N(x['地址'])]
h55r = [x for x in rent if '合江街55巷' in N(x['地址'])]
print('合江街55巷: 買賣', len(h55s), '租賃', len(h55r))
