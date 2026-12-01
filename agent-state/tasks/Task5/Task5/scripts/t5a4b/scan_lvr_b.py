# 5A-4b 實價登錄：12季 台北a檔 中山區 → geolib2(OSM) 定位 → 範圍(300m∪四邊形) 公寓2-4F 買賣＋55巷全巷
import zipfile, csv, io, json, re, sys
sys.path.insert(0, '/home/kevin/Task5/scripts/t5a4b')
import geolib2 as G
D = '/home/kevin/Task5/data/t5a4/'
CUT = '1121122'
SEASONS = ['112S4','113S1','113S2','113S3','113S4','114S1','114S2','114S3','114S4','115S1','115S2','115S3']
N = G.N

def rows_from(z, name):
    try: raw = z.read(name)
    except KeyError: return []
    txt = raw.decode('utf-8-sig', 'replace')
    rd = csv.DictReader(io.StringIO(txt))
    return [r0 for r0 in rd if (r0.get('鄉鎮市區') or '').strip() and not (r0.get('鄉鎮市區') or '').startswith('The')]

def to_ping(sqm):
    try: return round(float(sqm) / 3.305785, 2)
    except: return None

CN = {'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'十':10}
def cn2int(s):
    s = s.strip()
    if s.isdigit(): return int(s)
    if s == '十': return 10
    m = re.match(r'^([一二三四五六七八九])?十([一二三四五六七八九])?$', s)
    if m: return (CN.get(m.group(1),1))*10 + (CN.get(m.group(2),0) if m.group(1) else CN.get(m.group(2),0) or 0)
    return CN.get(s)

def floor_ok(fl):
    m = re.match(r'^([一二三四五六七八九十\d]+)', str(fl or ''))
    v = cn2int(m.group(1)) if m else None
    return v in (2, 3, 4)

sale, rent, lane55 = [], [], []
for season in SEASONS:
    z = zipfile.ZipFile(f'/mnt/d/h-data/lvr-cache/season/{season}.zip')
    bmap = {r0['編號']: r0 for r0 in rows_from(z, 'a_lvr_land_a_build.csv')}
    for r0 in rows_from(z, 'a_lvr_land_a.csv'):
        if N(r0['鄉鎮市區']) != '中山區': continue
        addr = N(r0['土地位置建物門牌'])
        day = re.sub(r'\D', '', (r0['交易年月日'] or ''))
        is55 = '合江街55巷' in addr
        apt = '公寓' in (r0['建物型態'] or '')
        fl = r0['移轉層次']
        g = G.geo(addr)
        if not g: 
            if is55:
                pass
            else:
                continue
        lat, lng, prec = g if g else (None, None, '未定位')
        tag, dd = (G.area(lat, lng) if g else (None, 99999))
        b = bmap.get(r0['編號'], {})
        rec = {'季': season, '案號': r0['編號'], '日': r0['交易年月日'], '標的': r0['交易標的'],
               '地址': r0['土地位置建物門牌'], '距離m': dd, '範圍': tag, '定位': prec,
               '建物型態': r0['建物型態'], '層': f"{fl}/{r0['總樓層數']}",
               '總價萬': round(int(r0['總價元'])/10000, 1) if (r0['總價元'] or '').isdigit() else None,
               '單價萬每坪': round(float(r0['單價元平方公尺'])/3.305785/10000, 2) if (r0['單價元平方公尺'] or '').strip() else None,
               '建坪': to_ping(r0['建物移轉總面積平方公尺']), '土地坪': to_ping(r0['土地移轉總面積平方公尺']),
               '格局': f"{r0['建物現況格局-房']}房{r0['建物現況格局-廳']}廳{r0['建物現況格局-衛']}衛",
               '建材': r0['主要建材'], '完成年月': r0['建築完成年月'], '屋齡': b.get('屋齡', ''),
               '電梯': r0.get('電梯', ''), '車位': (r0['車位類別'] or '') + (f"(車位{round(int(r0['車位總價元'])/10000,0)}萬)" if r0.get('車位總價元') else ''),
               '備註': r0['備註'], '使用分區': r0['都市土地使用分區'], '移轉情形': b.get('移轉情形', '')}
        y3 = day >= CUT
        if is55:
            lane55.append(rec)
        elif tag and apt and floor_ok(fl) and y3 and '车位' not in (r0['交易標的'] or '') and '車位' not in (r0['交易標的'] or ''):
            sale.append(rec)
    rbmap = {r0['編號']: r0 for r0 in rows_from(z, 'a_lvr_land_c_build.csv')}
    for r0 in rows_from(z, 'a_lvr_land_c.csv'):
        if N(r0['鄉鎮市區']) != '中山區': continue
        addr = N(r0['土地位置建物門牌'])
        day = re.sub(r'\D', '', (r0['租賃年月日'] or ''))
        is55 = '合江街55巷' in addr
        apt = '公寓' in (r0['建物型態'] or '')
        fl = r0['租賃層次']
        if not (is55 or (apt and floor_ok(fl) and day >= CUT)): continue
        g = G.geo(addr)
        lat, lng, prec = g if g else (None, None, '未定位')
        tag, dd = (G.area(lat, lng) if g else (None, 99999))
        if not is55 and not tag: continue
        rb = rbmap.get(r0['編號'], {})
        rent.append({'季': season, '案號': r0['編號'], '日': r0['租賃年月日'], '地址': r0['土地位置建物門牌'],
                     '距離m': dd, '範圍': tag, '定位': prec, '建物型態': r0['建物型態'],
                     '層': f"{fl}/{r0['總樓層數']}", '月租元': int(r0['總額元']),
                     '坪': to_ping(r0['建物總面積平方公尺']), '格局': f"{r0['建物現況格局-房']}房{r0['建物現況格局-廳']}廳",
                     '備註': r0['備註'], '移轉情形': rb.get('移轉情形', ''), 'is55': is55})

sale.sort(key=lambda x: (x['日'] or ''), reverse=True)
rent.sort(key=lambda x: (x['日'] or ''), reverse=True)
lane55.sort(key=lambda x: (x['日'] or ''), reverse=True)
json.dump(sale, open(D + 'lvr_sale_v2.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(rent, open(D + 'lvr_rent_v2.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(lane55, open(D + 'lvr_lane55_v2.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('買賣 範圍內公寓2-4F 3年內:', len(sale))
print('租賃(55巷＋範圍公寓2-4F):', len(rent))
print('55巷全巷買賣(含舊):', len(lane55))
