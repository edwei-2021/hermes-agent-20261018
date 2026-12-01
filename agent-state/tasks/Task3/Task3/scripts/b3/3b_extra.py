# 任務3B 補強：每個標的 → 附近實價登錄買賣（距離/日期排名＋案號）＋附近出租案件（591 租盤＋供給量）
# 輸入 rows3b.json；輸出 extra3b.json（key=url）。邏輯沿自 3A match3a.py，法拍清單無建物型態欄故以同區+路段+坪數窗配對。
# 租盤池：~/.hermes/data/rentpool/rent_pool_tn_ks-<取池日>.json（591 在租盤快照，1-2 週内可用；過舊重跑 3A rent_pool3a.py 重取）
import json, os, pickle, re, math, glob, collections as _c
import datetime as _dt

D = lambda p: os.path.expanduser(p)
B = D('~/.hermes/cache/scratch/b3')
LVR = {'台南市': D('~/.hermes/cache/lvr/lvr_tn.pkl'), '高雄市': D('~/.hermes/cache/lvr/lvr_ks.pkl')}
LVR_RENT = {'台南市': D('~/.hermes/cache/lvr/lvr_rent_tn.pkl'), '高雄市': D('~/.hermes/cache/lvr/lvr_rent_ks.pkl')}

ROWS = json.load(open(f'{B}/rows3b.json'))
TYMAP = json.load(open(f'{B}/typ3b.json')) if os.path.exists(f'{B}/typ3b.json') else {}
pool_f = sorted(glob.glob(D('~/.hermes/data/rentpool/rent_pool_tn_ks-*.json')))[-1]
POOL = json.load(open(pool_f))
print('租盤池', pool_f)
import sys
sys.path.insert(0, D('~/.hermes/skills/tw-auction-property-scan/scripts'))
from door_geo import DoorDB
GEOC = DoorDB()
GC = f'{B}/geo3b2.json'
geo = json.load(open(GC)) if os.path.exists(GC) else {}

FW = str.maketrans('０１２３４５６７８９', '0123456789')
def rb(s):
    s = (s or '').translate(FW)
    s = re.sub(r'^[一-龥]{2,4}市[一-龥]{1,3}[區區]', '', s)
    s = re.sub(r'^[一-龥]{1,3}[區區]', '', s)
    m = re.match(r'(.+?(?:路|街|道|巷|區))', s)
    base = m.group(1) if m else s[:8]
    base = re.sub(r'(\d+)巷$', '', base)
    return base

def key_same(a, b):
    if not a or not b: return False
    if a == b: return True
    na = re.sub(r'[0-9十]+段?', '', a); nb = re.sub(r'[0-9十]+段?', '', b)
    if na and nb and (a.startswith(nb) or b.startswith(na)): return True
    return False

def km(a, b):
    return round(math.hypot((a[0]-b[0])*111.19, (a[1]-b[1])*102.0), 2)

def gcoord(city, dist, q):
    if not q: return None
    k = f'{city}|{dist}|{q}'
    if k in geo: return geo[k]
    r = GEOC.geo(q if q.startswith(('台南市', '高雄市')) else f'{city}{dist}{q}')
    v = [round(r[0], 6), round(r[1], 6), r[2]] if r else None
    geo[k] = v
    return v

def num(x):
    try: return float(str(x).replace(',', ''))
    except Exception: return None

def typ(t):
    t = t or ''
    if '大楼' in t or '大樓' in t: return '電梯大樓'
    if '華廈' in t or '华厦' in t: return '華廈'
    if '透天' in t or '别墅' in t or '別墅' in t or '洋房' in t: return '透天厝'
    if '公寓' in t: return '公寓'
    return None or (t[:6] if t else '')

def cls_of(x):
    # 實登建物型態「三樓公寓」= 3層 standalone 透天（非公寓！）；純「公寓」才是舊公寓
    x = x or ''
    if '透天' in x or '別墅' in x or '别墅' in x: return '透天厝'
    if re.match(r'^[\d一二三四五六七八九十]+樓公寓', x): return '透天厝'
    if '公寓' in x: return '公寓'
    if '華廈' in x or '华厦' in x: return '華廈'
    if '大樓' in x or '大楼' in x: return '電梯大樓'
    return None

SALE = {}; LAND = {}; RENTL = {}
for city in LVR:
    H, L = pickle.load(open(LVR[city], 'rb'))
    SALE[city] = [r for r in H if (r.get('_date') or '') >= '2021-01-01' and (r.get('_unit') or 0) > 5]
    LAND[city] = [r for r in L if (r.get('_date') or '') >= '2022-01-01']
    ra = pickle.load(open(LVR_RENT[city], 'rb'))
    RENTL[city] = ra[0] if isinstance(ra, tuple) else ra

RENTLW = {}; RDIST = {}
for city in LVR:
    rows = RENTL[city]
    mx = max(r['date'] for r in rows if r.get('date'))
    y, m, d = int(mx[:4]), int(mx[5:7]), int(mx[8:10])
    lo = (_dt.date(y, m, d) - _dt.timedelta(days=365)).isoformat()
    RDIST[city] = _c.Counter(r['dist'] for r in rows if (r.get('date') or '') >= lo)
    RENTLW[city] = [(r['dist'], r['road'] or '') for r in rows if (r.get('date') or '') >= lo]

ZONE_CLASS = {'建': ('住', '商', '建'), '農': ('農', '林', '牧', '養殖')}
def zclass(zone):
    z = zone or ''
    if any(k in z for k in ZONE_CLASS['建']): return '建'
    if any(k in z for k in ZONE_CLASS['農']): return '農'
    return None

def seg_of(addr):
    m = re.search(r'([一-龥]{1,5}段)', addr or '')
    return m.group(1) if m else None

out = {}
for t in ROWS:
    city, dist = t['city'], t['district'].replace(t['city'], '')
    rec = {'sale_cands': [], 'rent_cands': [], 'land_cands': [], 'supply': None}
    troad = rb(t['addr'])
    dp = t['ping'] or 0
    tty = (TYMAP.get(t['url']) or {}).get('typ') or '未知'   # 標的建物形態（透天厝/華廈/電梯大樓/公寓/含推定/未知）
    tclass = ('透天厝' if '透天' in tty else '公寓' if '公寓' in tty else
              '華廈' if '華廈' in tty else '電梯大樓' if '大樓' in tty else '未知')
    rec['typ'] = tty
    rec['typ_src'] = (TYMAP.get(t['url']) or {}).get('src', '')
    if t['kind'] == '房屋':
        cs = []
        for r in SALE[city]:
            if r['_dist'] != dist: continue
            u = num(r.get('_unit')); pg = num(r.get('_ping'))
            if not u or not pg or u < 6 or u > 150: continue
            hi = dp * 1.6 if dp >= 20 else max(dp * 1.6, 32)
            if not (dp * 0.5 <= pg <= hi): continue
            road = r.get('_road') or ''
            ctype = cls_of(r.get('建物型態')) or typ(r.get('建物型態'))
            cs.append({'road': road, 'same': key_same(road, troad),
                       'ctype': ctype or '其他',
                       'same_typ': tclass == '未知' or ctype == tclass,
                       'addr': (r.get('土地位置建物門牌') or '').strip(),
                       'date': r.get('_date'), 'ping': pg, 'unit': u,
                       'price': num(r.get('總價元')),
                       'lay': f"{r.get('建物現況格局-房','')}{r.get('建物現況格局-廳','')}厅",
                       'typ': typ(r.get('建物型態')),
                       'no': (r.get('编号') or r.get('編號') or '').strip()})
        cs.sort(key=lambda c: (not c['same'],))
        for c in cs:
            gc = gcoord(city, dist, c['addr']) or gcoord(city, dist, c['road'])
            c['km'] = km(t['ll'], gc) if t.get('ll') and gc else None
        cs.sort(key=lambda c: (not c['same'], not c['same_typ'], c['km'] if c['km'] is not None else 99))
        rec['sale_cands'] = cs[:60]
        want = '套房' if (tclass == '未知' and dp and dp < 14) else '整層'
        dpool = POOL.get(city, {}).get(dist, {})
        rc = []
        for cid, c in dpool.items():
            pg = c.get('ping'); rt = c.get('rent')
            if not pg or not rt or rt < 3000 or rt > 90000: continue
            if dp and not (dp * 0.4 <= pg <= dp * 1.7): continue
            lay = c.get('lay') or ''
            cls = '套房' if ('套房' in lay or '雅房' in lay) else '整层'
            cr = rb(c.get('road') or '')
            rc.append({'cid': cid, 'road': cr, 'same': key_same(cr, troad), 'cls': cls,
                       'ping': pg, 'rent': rt, 'lay': lay, 'txt': (c.get('txt') or '')[:60],
                       'det': 0 if (tclass != '透天厝' or re.search(r'透天|整棟|整層|店面', c.get('txt') or '')) else 1,
                       'penalty': (0 if (cls == '套房') == (want == '套房') else 1)})
        rc.sort(key=lambda c: (not c['same'], c['penalty'], c['det'], abs(c['ping'] - (dp or c['ping']))))
        for c in rc:
            gc = gcoord(city, dist, c['road'])
            c['km'] = km(t['ll'], gc) if t.get('ll') and gc else None
        rec['rent_cands'] = rc[:40]
        cnt = {'road': sum(1 for x in RENTLW[city] if x[0] == dist and key_same(x[1], troad)),
               'dist': RDIST[city].get(dist, 0)}
        rec['supply'] = {'city_total': sum(len(v) for v in POOL.get(city, {}).values()),
                         'dist': len(dpool),
                         'same_road': sum(1 for c in dpool.values() if key_same(rb(c.get('road') or ''), troad)),
                         'floor_class': sum(1 for c in dpool.values() if (('套房' in (c.get('lay') or '')) == (want == '套房'))),
                         'rent_deals12': cnt}
    else:
        zc = zclass(t.get('zone'))
        seg = seg_of(t['addr'])
        cs = []
        for r in LAND[city]:
            if r['_dist'] != dist: continue
            u = num(r.get('_unit')); pg = num(r.get('_ping'))
            if not u or not pg or u <= 0: continue
            if dp and not (dp * 0.4 <= pg <= dp * 1.8): continue
            rz = (r.get('都市土地使用分區') or '') + (r.get('非都市土地使用編定') or '') + (r.get('非都市土地使用分區') or '')
            rzc = zclass(rz)
            if zc and rzc and zc != rzc: continue
            addr2 = (r.get('土地位置建物門牌') or '').strip()
            road = r.get('_road') or ''
            hit_seg = bool(seg) and (seg in addr2 or seg in road)
            cs.append({'seg': hit_seg, 'addr': addr2 or road, 'date': r.get('_date'),
                       'ping': pg, 'unit': u, 'price': num(r.get('總價元')),
                       'zone': next((r.get(k) for k in ('都市土地使用分區', '非都市土地使用編定', '非都市土地使用分區') if r.get(k)), ''),
                       'no': (r.get('编号') or r.get('編號') or '').strip()})
        cs.sort(key=lambda c: c['date'] or '', reverse=True)
        cs.sort(key=lambda c: (not c['seg'],))
        rec['land_cands'] = cs[:40]
    out[t['url']] = rec
    print('.', end='', flush=True)

json.dump(out, open(f'{B}/extra3b.json', 'w'), ensure_ascii=False)
json.dump(geo, open(GC, 'w'), ensure_ascii=False)
nh = sum(1 for r in ROWS if r['kind'] == '房屋')
print(f'\nEXTRA DONE 房屋 {nh} 土地 {len(ROWS)-nh}；房屋有實價 {sum(1 for k,v in out.items() if v["sale_cands"])} 土地有同段 {sum(1 for k,v in out.items() if v["land_cands"])}')
