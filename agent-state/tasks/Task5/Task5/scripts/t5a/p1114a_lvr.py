# 任務1114A：兩件拍定案 3km/3年 相似實價登錄（lvr-cache 112S4~115S3）
# A=新世界/松勤九號Villa(信義區松勤街9號5樓-8，15.7建坪不含車+5.3車位，屋齡19，電梯大樓)
# B=芝蘭名廈(松山區南京東路五段59巷30弄18號7樓，53.4坪，屋齡45，7層RC)
import csv, io, json, math, os, sys, zipfile
sys.path.insert(0, os.path.expanduser('~/.hermes/skills/tw-auction-property-scan/scripts'))
from door_geo import DoorDB

D = os.path.expanduser('~/Task5/data/t5a/p1114a')
SEASON = '/mnt/d/h-data/lvr-cache/season'
SEASONS = ['112S4','113S1','113S2','113S3','113S4','114S1','114S2','114S3','114S4','115S1','115S2','115S3']
db = DoorDB('/mnt/d/h-data/geo/door_taipei.db')

TARGETS = {
    'A': {'lat': 25.03204, 'lng': 121.56265, 'near': {'信義區','大安區','松山區','中山區','中正區','文山區','內湖區'},
          'forms': ('電梯大楼', '电梯大楼', '高楼', '華廈', '华厦'),
          'ping': (12, 30), 'addr_key': '松勤街9號'},
    'B': {'lat': 25.05271, 'lng': 121.55920, 'near': {'松山區','中山區','大安區','信義區','內湖區','中正區'},
          'forms': ('電梯大楼', '电梯大楼', '華廈', '华厦', '高楼'),
          'ping': (38, 70), 'addr_key': '南京东路五段59巷30弄18号', 'min_floors': 6, 'min_age': 30},
}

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

def norm(s):
    return (s or '').translate(str.maketrans('０１２３４５６７８９號巷弄樓臺段', '0123456789号巷弄楼台段'))

rows = {'A': [], 'B': []}
same = []
for sea in SEASONS:
    zp = f'{SEASON}/{sea}.zip'
    if not os.path.exists(zp):
        print('missing', sea); continue
    z = zipfile.ZipFile(zp)
    raw = z.read('a_lvr_land_a.csv')
    txt = None
    for enc in ('utf-8-sig', 'big5', 'utf-8'):
        try:
            txt = raw.decode(enc); break
        except Exception:
            continue
    rd = csv.DictReader(io.StringIO(txt))
    for row in rd:
        subj = str(row.get('交易標的') or '')
        if not (subj.startswith('房地') or subj == '建物'): continue
        dist = (row.get('鄉鎮市區') or '').strip()
        if dist not in (TARGETS['A']['near'] | TARGETS['B']['near']): continue
        addr = norm((row.get('土地位置建物門牌') or '').strip())
        if not addr.startswith('台北市'): addr = '台北市' + addr
        try:
            tp = float(row.get('總價元'))
        except Exception:
            continue
        try:
            upsqm = float(row.get('單價元平方公尺'))
        except Exception:
            upsqm = None
        try:
            bp = float(row.get('建物移轉總面積平方公尺')) / 3.3
        except Exception:
            bp = None
        form = norm(row.get('建物型態'))
        floors = row.get('總樓層數')
        CN = {'零':0,'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'十':10}
        def cn2int(s):
            s = str(s or '')
            if s.isdigit():
                return int(s)
            s = s.replace('層', '').replace('樓', '')
            if not s or any(c not in CN for c in s):
                return None
            if '十' in s:
                a, _, b = s.partition('十')
                return (CN.get(a, 1) or 1) * 10 + (CN.get(b, 0) if b else 0)
            return CN.get(s)

        try:
            fl_total = cn2int(str(floors).split('/')[1]) if '/' in str(floors) else cn2int(floors)
        except Exception:
            fl_total = None
        age = None
        y = str(row.get('建築完成年月') or '').strip()
        if y:
            try:
                if len(y) == 7:
                    age = int(y[:3]) + 1911
                elif len(y) == 8:
                    age = int(y[:4])
                elif '/' in y:
                    yy = int(y.split('/')[0]); age = yy + 1911 if yy < 100 else yy
            except Exception:
                age = None
        if '松勤街9号' in addr or '松勤街9號' in addr:
            same.append({'sea': sea, 'date': row.get('交易年月日'), 'addr': addr, 'form': form,
                         'floor': row.get('移轉層次'), 'floors': floors,
                         'price_wan': round(tp/10000, 1),
                         'unit_wan_ping': round(upsqm*3.3/10000, 1) if upsqm else None,
                         'bld_ping': round(bp, 1) if bp else None})
        if bp is None or upsqm is None: continue
        g = geo(addr)
        if not g: continue
        for k, T in TARGETS.items():
            if dist not in T['near']: continue
            if not any(f in form for f in ('大楼', '大楼', '華廈', '华厦', '高楼', '公寓')): continue
            if '公寓' in form and not (fl_total is not None and fl_total >= 6) and k == 'B': continue
            if '公寓' in form and k == 'A': continue  # A 同型=電梯大樓
            if not (T['ping'][0] <= bp <= T['ping'][1]): continue
            if k == 'B':
                if fl_total is not None and fl_total < 6: continue
                if age is not None and (2026 - age) < 30: continue
            dkm = hav(T['lat'], T['lng'], g[0], g[1])
            if dkm > 3.0: continue
            rows[k].append({'sea': sea, 'date': row.get('交易年月日'), 'addr': addr, 'dist2': dist,
                            'form': form, 'floor': row.get('移轉層次'), 'floors': floors, 'age': age,
                            'price_wan': round(tp/10000, 1),
                            'unit_wan_ping': round(upsqm*3.3/10000, 1),
                            'bld_ping': round(bp, 1), 'dgeo': round(dkm, 2), 'lvl': g[2]})
    print(sea, 'A cum', len(rows['A']), 'B cum', len(rows['B']), 'same', len(same), flush=True)

json.dump({'A': rows['A'], 'B': rows['B'], 'same_bld': same}, open(D + '/lvr1114a.json', 'w'), ensure_ascii=False, indent=0)

import statistics as st
def med(xs): return round(st.median(xs), 1) if xs else None
for k in ('A', 'B'):
    rs = rows[k]
    units = [r['unit_wan_ping'] for r in rs if r['unit_wan_ping']]
    prices = [r['price_wan'] for r in rs]
    r12 = [r for r in rs if (r['date'] or '') >= '114/11']
    u12 = [r['unit_wan_ping'] for r in r12 if r['unit_wan_ping']]
    p12 = [r['price_wan'] for r in r12]
    print(f'{k}: n={len(rs)} 3yr unit_med={med(units)} mean={round(st.mean(units),1) if units else None} price_med={med(prices)} | last12mo n={len(r12)} unit_med={med(u12)} price_med={med(p12)}')
print('same_bld_n', len(same))
