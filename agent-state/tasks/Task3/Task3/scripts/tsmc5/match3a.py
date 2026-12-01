# 任務3A 比對：每個參考標的 → 實價登錄3筆(2021後,性質近,距離排名) + 出租3筆 + 供给量
import json, os, re, pickle, math, time, urllib.request, urllib.parse, statistics
D = os.path.expanduser
B = D('~/Task3/data/tsmc5')
LVR = {'台南市': D('~/.hermes/cache/lvr/lvr_tn.pkl'), '高雄市': D('~/.hermes/cache/lvr/lvr_ks.pkl')}
LVR_RENT = {'台南市': D('~/.kevin_placeholder'), '高雄市': ''}
LVR_RENT = {'台南市': D('~/.hermes/cache/lvr/lvr_rent_tn.pkl'), '高雄市': D('~/.hermes/cache/lvr/lvr_rent_ks.pkl')}
TGT = json.load(open(f'{B}/targets3a.json'))
POOL = json.load(open(f'{B}/rent_pool3a.json'))
GC = f'{B}/geo3a.json'
geo = json.load(open(GC)) if os.path.exists(GC) else {}

FW = str.maketrans('０１２３４５６７８９', '0123456789')

def rb(s):
    s = (s or '').translate(FW)
    s = re.sub(r'^[一-龥]{2,4}市[一-龥]{1,3}[區區]', '', s)
    s = re.sub(r'^[一-龥]{1,3}[區區]', '', s)
    m = re.match(r'(.+?(?:路|街|道|巷|區))', s)
    base = m.group(1) if m else s[:8]
    base = re.sub(r'(\d+)巷$', '', base)
    base = re.sub(r'([一二三四五六七八九十]+)(?=街|路|道)$', lambda mm: mm.group(1), base)
    return base

def key_same(a, b):
    if not a or not b: return False
    if a == b: return True
    na = re.sub(r'[0-9十]+段?', '', a); nb = re.sub(r'[0-9十]+段?', '', b)
    if na and nb and (a.startswith(nb) or b.startswith(na)): return True
    return False

def km(a, b):
    return round(math.hypot((a[0]-b[0])*111.19, (a[1]-b[1])*102.0), 2)

# 坐標一律走官方門牌資料庫（高雄115.06/台南114.10 內政部門牌），不再用外部 geocode 服務
from doorlib import DoorDB
GEOC = DoorDB()
GC2 = f'{B}/geo3a2.json'
geo = json.load(open(GC2)) if os.path.exists(GC2) else {}

def gcoord(city, dist, q):
    """q=完整門牌地址 或 道路名。回傳 [lat,lng,level] 或 None"""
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
    return None

#  preload lvr
SALE = {}; RENTL = {}
for city in ['台南市', '高雄市']:
    SALE[city] = [r for r in pickle.load(open(LVR[city], 'rb'))[0]
                  if (r.get('_date') or '') >= '2021-01-01' and typ(r.get('建物型態')) and (r.get('_unit') or 0) > 5]
    ra = pickle.load(open(LVR_RENT[city], 'rb'))
    rr = ra[0] if isinstance(ra, tuple) else ra
    RENTL[city] = rr

# 租賃實價：近12月視窗（各市取其最新date往前12月）
RENTLW = {}; RDIST = {}
import datetime as _dt
for city in ['台南市', '高雄市']:
    rows = RENTL[city]
    mx = max(r['date'] for r in rows if r.get('date'))
    y, m, d = int(mx[:4]), int(mx[5:7]), int(mx[8:10])
    lo = (_dt.date(y, m, d) - _dt.timedelta(days=365)).isoformat()
    sel = [(r['dist'], r['road'] or '', r['date']) for r in rows if (r.get('date') or '') >= lo]
    RENTLW[city] = sel
    import collections as _c
    RDIST[city] = _c.Counter(x[0] for x in sel)
    print(city, 'rent window', lo, '~', mx, len(sel), flush=True)

out = {}
for city in ['台南市', '高雄市']:
    out[city] = {}
    pool = POOL.get(city, {})
    for grp in ('profit30', 'tsmc10'):
        for t in TGT[city][grp]:
            troad = rb(t.get('addr') or t['street'])
            ttyp = typ(t['typ']) or t['typ']
            dp = t['ping']
            # --- 實價候選 ---
            cs = []
            for r in SALE[city]:
                if r['_dist'] != t['district']: continue
                if typ(r.get('建物型態')) != ttyp: continue
                u = num(r.get('_unit')); pg = num(r.get('_ping'))
                if not u or not pg or u < 6 or u > 150: continue
                hi = dp * 1.6 if dp >= 20 else max(dp * 1.6, 32)
                if not (dp * 0.5 <= pg <= hi): continue
                yr = r.get('_yr')
                if yr and t.get('yr') and isinstance(t['yr'], int):
                    pass
                road = r.get('_road') or ''
                same = key_same(road, troad)
                cs.append({'road': road, 'same': same, 'addr': (r.get('土地位置建物門牌') or '').strip(),
                           'date': r.get('_date'), 'yr': yr, 'ping': pg, 'unit': u,
                           'price': num(r.get('總價元')), 'lay': f"{r.get('建物現況格局-房','')}{r.get('建物現況格局-廳','')}厅",
                           'no': (r.get('编号') or r.get('編號') or '').strip(),
                           'dist_same': True, 'typ': t['typ']})
            # 同區不足則擴到相鄰（以城內同型最近道路替代，標記）
            cs.sort(key=lambda c: (not c['same'],))
            for c in cs:
                gc = gcoord(city, t['district'], c['addr']) or gcoord(city, t['district'], c['road'])
                c['km'] = km(t['latlng'], gc) if t.get('latlng') and gc else None
                c['km_src'] = gc[2] if gc else ''
            cs.sort(key=lambda c: (not c['same'], c.get('km') if c.get('km') is not None else 99))
            # Ed 11-03 規則：實價參考必為附近同類型，房屋半徑 2km 內（不足3件放寬至3km並註記；仍不足→無參考）
            cs2 = [c for c in cs if c.get('km') is not None and c['km'] <= 2.0]
            sale_lv = '2km內同型'
            if len(cs2) < 3:
                cs3 = [c for c in cs if c.get('km') is not None and c['km'] <= 3.0]
                if len(cs3) >= 3:
                    cs2, sale_lv = cs3, '2-3km同型(放寬)'
            med2 = round(statistics.median([c['unit'] for c in cs2]), 2) if len(cs2) >= 3 else None
            ratio2 = round(t['unit'] / med2, 3) if med2 and t.get('unit') else None
            cs = cs2
            # --- 出租候選 ---
            rcands = []
            dpool = pool.get(t['district'], {})
            want = '套房' if (t['typ'] == '電梯大樓' and dp < 14) else '整層'
            for cid, c in dpool.items():
                pg = c.get('ping'); rt = c.get('rent')
                if not pg or not rt or rt < 3000 or rt > 90000: continue
                if not (dp * 0.4 <= pg <= dp * 1.7): continue
                lay = c.get('lay') or ''
                cls = '套房' if ('套房' in lay or '雅房' in lay) else '整层'
                cr = rb(c.get('road') or '')
                same = key_same(cr, troad)
                rcands.append({'cid': cid, 'road': cr, 'same': same, 'cls': cls,
                               'want': want, 'ping': pg, 'rent': rt, 'lay': lay,
                               'txt': (c.get('txt') or '')[:60],
                               'penalty': (0 if (cls == '套房') == (want == '套房') else 1)})
            rcands.sort(key=lambda c: (not c['same'], c['penalty'], abs(c['ping'] - dp)))
            for c in rcands:
                gc = gcoord(city, t['district'], c['road'])
                c['km'] = km(t['latlng'], gc) if t.get('latlng') and gc else None
                c['km_src'] = gc[2] if gc else ''
            supply = {
                'dist_total': sum(len(v) for v in pool.values()),
                'dist': len(dpool),
                'same_road': sum(1 for c in dpool.values() if key_same(rb(c.get('road') or ''), troad)),
                'floor_class': sum(1 for c in dpool.values() if (('套房' in (c.get('lay') or '')) == (want == '套房'))),
            }
            # 近12月租賃實價筆數（同區/同路，視窗=資料最新date往前12月）
            cnt = {'dist': 0, 'road': 0}
            for r in RENTLW[city]:
                if r[0] != t['district']: continue
                if key_same(r[2], troad): cnt['road'] += 1
            cnt['dist'] = RDIST[city].get(t['district'], 0)
            supply['rent_deals12'] = cnt
            out[city].setdefault(grp, []).append({**{k: t.get(k) for k in ('id','city','district','street','addr','name','typ','price','ping','unit','lay','ratio','km','km_at','km_note','geo_src','url','latlng')},
                                                  'med2': med2, 'ratio2': ratio2, 'n2': len(cs2), 'sale_lv': sale_lv,
                                                  'sale_cands': cs[:60], 'rent_cands': rcands[:40], 'supply': supply})
    print(city, 'targets done', flush=True)
json.dump(out, open(f'{B}/match3a_raw.json', 'w'), ensure_ascii=False)
json.dump(geo, open(GC2, 'w'), ensure_ascii=False)
print('GEO_CACHED', len(geo))
