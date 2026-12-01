# 1114A追加：8件追蹤中法拍 下次拍賣底價 vs 3km/3年相似實登中位（比率→成交機率校準）
import csv, io, json, math, os, sys, zipfile, statistics as st
sys.path.insert(0, os.path.expanduser('~/.hermes/skills/tw-auction-property-scan/scripts'))
from door_geo import DoorDB

D = os.path.expanduser('~/Task5/data/t5a/p1114a')
SEASON = '/mnt/d/h-data/lvr-cache/season'
SEASONS = ['112S4','113S1','113S2','113S3','113S4','114S1','114S2','114S3','114S4','115S1','115S2','115S3']
db = DoorDB('/mnt/d/h-data/geo/door_taipei.db')

# filters: ping band, min/max age, min floors, form 公寓 allow?
TARGETS = {
 'hg_皇宮':   {'addr':'台北市中山區新生北路三段43號','ping':(38,70),'age':(30,None),'fl_min':6,'apt':True,
               'next':'三拍11/17','bid_w':2124,'t_ping':47.33,'note':'48年/11層電梯/部分點交/無車/4套房收租'},
 'hb_紅寶石': {'addr':'台北市中山區林森北路107巷84號','ping':(30,60),'age':(25,None),'fl':(5,12),'apt':True,
               'next':'一拍11/18','bid_w':3575,'t_ping':40.1,'note':'7層RC雙建號/點交/無車/商業區'},
 'dyh_第一華廈':{'addr':'台北市中正區林森南路2號','ping':(12,30),'age':(30,None),'fl_min':5,'apt':True,
               'next':'二拍12/10(推)','bid_w':1641,'t_ping':17.9,'note':'47年/不點交/公同共有'},
 'gl_歌林':   {'addr':'台北市松山區南京東路五段50號','ping':(12,30),'age':(30,None),'fl_min':6,'apt':False,
               'next':'三拍11/18','bid_w':1123,'t_ping':16.54,'note':'46年大樓/點交空屋/低總價'},
 'myj_美妍家':{'addr':'台北市中正區中山北路二段93巷8號','ping':(30,60),'age':(10,30),'fl_min':7,'apt':False,
               'next':'三拍待公告(推)','bid_w':2406,'t_ping':42.81,'note':'21年/公設62.9%/附車/不點交+新違建限拆'},
 'sy_水源路': {'addr':'台北市中正區水源路153之1號','ping':(20,40),'age':(30,None),'apt':True,
               'next':'四拍2027/02/11(推)','bid_w':1226,'t_ping':27.8,'note':'不點交/土地持分362/10000'},
 'xsb_新生南':{'addr':'台北市中正區新生南路一段140巷9號','ping':(15,35),'age':(10,30),'fl_min':7,'apt':False,
               'next':'二拍12/01','bid_w':3060,'t_ping':27.45,'note':'1樓/點交/地坪持分3/12'},
 'mqc_民權東':{'addr':'台北市中山區民權東路二段135巷20弄4號','ping':(25,45),'age':(None,None),'apt':True,
               'next':'三拍待公告(推)','bid_w':1889,'t_ping':34.33,'note':'1樓/不點交/有增建'},
}
NEAR = {'中山區','中正區','大安區','松山區','大同區','信義區','文山區','內湖區','萬華區'}

def hav(la1, lo1, la2, lo2):
    R = 6371.0
    p1, p2 = math.radians(la1), math.radians(la2)
    dp, dl = math.radians(la2-la1), math.radians(lo2-lo1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(a))

def norm(s):
    return (s or '').translate(str.maketrans('０１２３４５６７８９號巷弄樓臺段', '0123456789号巷弄楼台段'))

gc = {}
def geo(addr):
    if addr not in gc:
        gc[addr] = db.geo(addr)
    return gc[addr]

for k, T in TARGETS.items():
    g = geo(norm(T['addr']))
    if not g:
        print('GEOFAIL', k, T['addr'], flush=True)
    T['latlng'] = g

CN = {'零':0,'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'十':10}
def cn2int(s):
    s = str(s or '').replace('層','').replace('樓','')
    if s.isdigit(): return int(s)
    if not s or any(c not in CN for c in s): return None
    if '十' in s:
        a, _, b = s.partition('十')
        return (CN.get(a,1) or 1)*10 + (CN.get(b,0) if b else 0)
    return CN.get(s)

rows = {k: [] for k in TARGETS}
for sea in SEASONS:
    zp = f'{SEASON}/{sea}.zip'
    if not os.path.exists(zp): continue
    raw = zipfile.ZipFile(zp).read('a_lvr_land_a.csv')
    txt = None
    for enc in ('utf-8-sig','big5','utf-8'):
        try: txt = raw.decode(enc); break
        except Exception: pass
    for row in csv.DictReader(io.StringIO(txt)):
        subj = str(row.get('交易標的') or '')
        if not (subj.startswith('房地') or subj == '建物'): continue
        dist = (row.get('鄉鎮市區') or '').strip()
        if dist not in NEAR: continue
        addr = norm((row.get('土地位置建物門牌') or '').strip())
        if not addr.startswith('台北市'): addr = '台北市' + addr
        try:
            upsqm = float(row.get('單價元平方公尺')); bp = float(row.get('建物移轉總面積平方公尺'))/3.3
            tp = float(row.get('總價元'))
        except Exception: continue
        form = norm(row.get('建物型態'))
        fls = row.get('總樓層數')
        fl_total = cn2int(str(fls).split('/')[1]) if '/' in str(fls) else cn2int(fls)
        age = None
        y = str(row.get('建築完成年月') or '').strip()
        if y:
            try:
                if len(y) == 7: age = int(y[:3]) + 1911
                elif len(y) == 8: age = int(y[:4])
            except Exception: age = None
        bage = (2026 - age) if age else None
        g = geo(addr)
        if not g: continue
        for k, T in TARGETS.items():
            if not T.get('latlng'): continue
            lo, hi = T['ping']
            if not (lo <= bp <= hi): continue
            amin, amax = T.get('age', (None, None))
            if amin is not None and (bage is None or bage < amin): continue
            if amax is not None and (bage is not None and bage > amax): continue
            if T.get('fl_min') and fl_total is not None and fl_total < T['fl_min']: continue
            if T.get('fl') and fl_total is not None and not (T['fl'][0] <= fl_total <= T['fl'][1]): continue
            is_apt = '公寓' in form
            if is_apt and not T.get('apt'): continue
            if not any(f in form for f in ('大楼','華廈','华厦','高楼','公寓','大廈','大夏')): continue
            dkm = hav(T['latlng'][0], T['latlng'][1], g[0], g[1])
            if dkm > 3.0: continue
            rows[k].append({'date': row.get('交易年月日'),'unit': round(upsqm*3.3/10000,1),
                            'wan': round(tp/10000,1),'bp': round(bp,1),'age': bage,'fl': fl_total,
                            'form': form,'addr': addr})
    print(sea, {k: len(v) for k, v in rows.items()}, flush=True)

def roc(dstr):
    s = str(dstr or '').replace('/','')
    if len(s) >= 6:
        try: return (int(s[:3])+1911, int(s[3:5]))
        except Exception: return None
def med(xs): return round(st.median(xs),1) if xs else None
out = {}
for k, T in TARGETS.items():
    rs = rows[k]
    units = [r['unit'] for r in rs]
    r12 = [r for r in rs if (roc(r['date']) or (0,0)) >= (2025,11)]
    u12 = [r['unit'] for r in r12]
    um = med(units)
    bid_up = round(T['bid_w']/T['t_ping'],1)
    ratio = round(bid_up/um,3) if um and bid_up else None
    ratio12 = round(bid_up/med(u12),3) if med(u12) else None
    out[k] = {'n': len(rs),'unit_med': um,'price_med': med([r['wan'] for r in rs]),
              'n12': len(r12),'unit_med12': med(u12),
              'next': T['next'],'bid_w': T['bid_w'],'bid_up': bid_up,
              'ratio': ratio,'ratio12': ratio12,'note': T['note'],'geo': bool(T.get('latlng'))}
    print(k, json.dumps(out[k], ensure_ascii=False), flush=True)
json.dump(out, open(D+'/ratio1114b.json','w'), ensure_ascii=False, indent=1)
print('DONE')
