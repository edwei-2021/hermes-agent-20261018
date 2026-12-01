# 任務6A 步驟4：3km 內、3 年內（112S4~115S3）公寓型實價登錄
import csv, io, json, math, os, sys, zipfile
sys.path.insert(0, os.path.expanduser('~/.hermes/skills/tw-auction-property-scan/scripts'))
from door_geo import DoorDB

D = os.path.expanduser('~/Task6A/data/t6a')
SEASON = '/mnt/d/h-data/lvr-cache/season'
SEASONS = ['112S4','113S1','113S2','113S3','113S4','114S1','114S2','114S3','114S4','115S1','115S2','115S3']
NEAR = {'大安區','中正區','信義區','文山區','中山區','萬華區'}  # lvr CSV 鄉鎮市區欄無縣市前綴（詞彙映射教訓）

c0 = json.load(open(D + '/center.json'))
CLAT, CLON = c0['lat'], c0['lng']
db = DoorDB('/mnt/d/h-data/geo/door_taipei.db')

def hav(la1, lo1, la2, lo2):
    R = 6371.0
    p1, p2 = math.radians(la1), math.radians(la2)
    dp, dl = math.radians(la2-la1), math.radians(lo2-lo1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(a))

gc = {}
def geo(addr):
    if addr not in gc:
        gc[addr] = db.geo(addr)
    return gc[addr]

def p2(a):
    try: return round(float(a)/3.3, 2)
    except Exception: return None

rows, seen = [], set()
for sea in SEASONS:
    zp = f'{SEASON}/{sea}.zip'
    if not os.path.exists(zp): 
        print('missing', sea); continue
    z = zipfile.ZipFile(zp)
    fn = [n for n in z.namelist() if n == 'a_lvr_land_a.csv']
    if not fn: continue
    raw = z.read(fn[0])
    for enc in ('utf-8-sig', 'big5', 'utf-8'):
        try:
            txt = raw.decode(enc); break
        except Exception: continue
    rd = csv.DictReader(io.StringIO(txt))
    n = 0
    for row in rd:
        subj = str(row.get('交易標的') or '')
        if not (subj.startswith('房地') or subj == '建物'): continue  # 實登值為「房地(土地+建物)…」
        if '公寓' not in (row.get('建物型態') or ''): continue  # 實登值為「公寓(5樓含以下無電梯)」
        dist = (row.get('鄉鎮市區') or '').strip()
        if dist not in NEAR: continue
        addr = (row.get('土地位置建物門牌') or '').strip()
        # 實登門牌為「臺北市」＋全形數字（１６５巷１５號三樓）→ 正規化到與 door_taipei.db 同字彙表
        addr = addr.translate(str.maketrans('０１２３４５６７８９號巷弄樓臺段', '0123456789號巷弄楼台段'))
        if not addr.startswith('台北市'): addr = '台北市' + addr
        g = geo(addr)
        if not g: continue
        dkm = hav(CLAT, CLON, g[0], g[1])
        if dkm > 3.0: continue
        kid = row.get('編號') or addr
        if kid in seen: continue
        seen.add(kid)
        try: tp = float(row.get('總價元'))
        except Exception: continue
        try: upsqm = float(row.get('單價元平方公尺'))
        except Exception: upsqm = None
        rows.append({
            'season': sea, 'date': row.get('交易年月日'), 'addr': addr, 'dist': dist,
            'form': row.get('建物型態'), 'floor': row.get('移轉層次'), 'floors': row.get('總樓層數'),
            'room': f"{row.get('建物現況格局-房','')}房{row.get('建物現況格局-廳','')}廳",
            'price_wan': round(tp/10000, 1),
            'unit_wan_ping': round(upsqm*3.3/10000, 1) if upsqm else None,
            'bld_ping': p2(row.get('建物移轉總面積平方公尺')),
            'land_ping': p2(row.get('土地移轉總面積平方公尺')),
            'age': row.get('建築完成年月'), 'note': row.get('備註') or '',
            'gno': kid, 'dgeo': round(dkm, 2), 'lvl': g[2],
        })
        n += 1
    print(f'{sea}: +{n} (cum {len(rows)})', flush=True)

rows.sort(key=lambda r: r['date'] or '', reverse=True)
json.dump(rows, open(D + '/lvr_6a.json', 'w'), ensure_ascii=False, indent=0)
taishun = [r for r in rows if '泰順街50巷' in r['addr']]
print(f'LVR_DONE total={len(rows)} 泰順街50巷件={len(taishun)}', flush=True)
for r in taishun[:10]:
    print('  泰順50巷:', r['date'], r['addr'], r['price_wan'], '萬', r['bld_ping'], '坪', r['form'])
