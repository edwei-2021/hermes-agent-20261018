# 任務3A 嘉義縣市 比對：每標的 → 實價登錄候選(24月,距離排名) + 出租候選 + 供給量 → match_cy_raw.json
import json, os, re, pickle, math, datetime as dt
D = os.path.expanduser
B = D('~/.hermes/cache/scratch/cy3a')
TGT = json.load(open(f'{B}/targets_cy.json'))
POOL = json.load(open(f'{B}/rent_pool_cy.json'))
geo = json.load(open(f'{B}/geo_cy.json'))
SALE_ALL = pickle.load(open(D('~/.hermes/cache/lvr/lvr_sale_cy.pkl'), 'rb'))
RENTL = pickle.load(open(D('~/.hermes/cache/lvr/lvr_rent_cy2.pkl'), 'rb'))

FW = str.maketrans('０１２３４５６７８９', '0123456789')

def rb(s):
    s = (s or '').translate(FW)
    s = re.sub(r'^(嘉義市|嘉義縣)', '', s)
    s = re.sub(r'^[一-龥]{1,4}[市鄉區]', '', s)
    s = re.sub(r'^[一-龥]{1,3}[區]', '', s)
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

def gcoord(city, dist, road):
    v = geo.get(f'{city}{dist}|{road}')
    return v if v else None

TMAP = {'住宅大樓': '電梯大樓', '華廈(10層含以下有電梯)': '華廈'}
SALE = [r for r in SALE_ALL if (r.get('_date') or '') >= '2024-11-01' and TMAP.get((r.get('建物型態') or '').strip(), (r.get('建物型態') or '').strip()) in ('電梯大樓', '華廈', '透天厝') and (r.get('_unit') or 0) > 5]
print('sale window rows', len(SALE))

# 租賃實價近12月窗
mx = max(r['date'] for r in RENTL if r.get('date'))
lo = (dt.date.fromisoformat(mx) - dt.timedelta(days=365)).isoformat()
SEL = [r for r in RENTL if (r.get('date') or '') >= lo]
import collections
RDIST = collections.Counter(r['dist'] for r in SEL)
print('rent window', lo, '~', mx, len(SEL))

out = {}
n = 0
for grp in ('profit', 'inrange'):
    out[grp] = []
    for t in TGT[grp]:
        n += 1
        city = t['city']
        troad = rb(t.get('addr') or t['street'])
        ttyp = typ(t['typ']) or t['typ']
        dp = t['ping']
        cs = []
        for r in SALE:
            if r['_dist'] != t['district'] or r['_city'] != city: continue
            rtyp = TMAP.get((r.get('建物型態') or '').strip(), (r.get('建物型態') or '').strip())
            if rtyp != ttyp and {rtyp, ttyp} != {'電梯大樓', '華廈'}: continue
            u = num(r.get('_unit')); pg = num(r.get('_ping'))
            if not u or not pg or u < 6 or u > 150: continue
            hi = dp * 1.6 if dp >= 20 else max(dp * 1.6, 32)
            if not (dp * 0.5 <= pg <= hi): continue
            road = r.get('_road') or ''
            cs.append({'road': road, 'same': key_same(road, troad),
                       'addr': (r.get('土地位置建物門牌') or '').strip(),
                       'date': r.get('_date'), 'yr': r.get('_yr'), 'ping': pg, 'unit': u,
                       'price': num(r.get('總價元')),
                       'lay': f"{r.get('建物現況格局-房','')}{r.get('建物現況格局-廳','')}厅",
                       'no': (r.get('编号') or r.get('編號') or '').strip(),
                       'typ': rtyp})
        cs.sort(key=lambda c: (not c['same'],))
        for c in cs:
            gc = gcoord(city, t['district'], c['road'])
            c['km'] = km(t['latlng'], gc) if t.get('latlng') and gc else None
        cs.sort(key=lambda c: (not c['same'], c.get('km') if c.get('km') is not None else 99))
        if len(cs) < 3:
            # 本區無/過少同型成交 → 全市同型最近案件補足（地址自帶鄰區名）
            seen_a = {c['addr'] for c in cs}
            xs = []
            for r in SALE:
                if r['_city'] != city or r['_dist'] == t['district']: continue
                rtyp = TMAP.get((r.get('建物型態') or '').strip(), (r.get('建物型態') or '').strip())
                if rtyp != ttyp and {rtyp, ttyp} != {'電梯大樓', '華廈'}: continue
                u = num(r.get('_unit')); pg = num(r.get('_ping'))
                if not u or not pg or u < 6 or u > 150: continue
                hi = dp * 1.6 if dp >= 20 else max(dp * 1.6, 32)
                if not (dp * 0.5 <= pg <= hi): continue
                addr = (r.get('土地位置建物門牌') or '').strip()
                if addr in seen_a: continue
                gc = gcoord(city, r['_dist'], r.get('_road') or '')
                d = km(t['latlng'], gc) if t.get('latlng') and gc else 99
                xs.append({'road': r.get('_road') or '', 'same': False, 'addr': addr,
                           'date': r.get('_date'), 'yr': r.get('_yr'), 'ping': pg, 'unit': u,
                           'price': num(r.get('總價元')),
                           'lay': f"{r.get('建物現況格局-房','')}{r.get('建物現況格局-廳','')}厅",
                           'no': (r.get('编号') or r.get('編號') or '').strip(),
                           'typ': rtyp, 'km': d})
            xs.sort(key=lambda c: c['km'])
            cs += xs[:3]
        # Ed 11-03 規則：實價參考必為附近同類型（≤2km；<3 件放寬至 3km 並註記；仍不足→無參考）
        import statistics
        cs2 = [c for c in cs if c.get('km') is not None and c['km'] <= 2.0]
        sale_lv = '2km內同型'
        if len(cs2) < 3:
            cs3 = [c for c in cs if c.get('km') is not None and c['km'] <= 3.0]
            if len(cs3) >= 3:
                cs2, sale_lv = cs3, '2-3km同型(放寬)'
        med2 = round(statistics.median([c['unit'] for c in cs2]), 2) if len(cs2) >= 3 else None
        cs = cs2
        rcands = []
        dpool = POOL.get(t['district'], {})
        want = '套房' if (t['typ'] == '電梯大樓' and dp < 14) else '整層'
        for cid, c in dpool.items():
            pg = c.get('ping'); rt = c.get('rent')
            if not pg or not rt or rt < 3000 or rt > 90000: continue
            if not (dp * 0.4 <= pg <= dp * 1.7): continue
            lay = c.get('lay') or ''
            cls = '套房' if ('套房' in lay or '雅房' in lay) else '整层'
            cr = rb(c.get('road') or '')
            rcands.append({'cid': cid, 'road': cr, 'same': key_same(cr, troad), 'cls': cls, 'want': want,
                           'ping': pg, 'rent': rt, 'lay': lay,
                           'penalty': (0 if (cls == '套房') == (want == '套房') else 1)})
        rcands.sort(key=lambda c: (not c['same'], c['penalty'], abs(c['ping'] - dp)))
        for c in rcands:
            gc = gcoord(city, t['district'], c['road'])
            c['km'] = km(t['latlng'], gc) if t.get('latlng') and gc else None
        supply = {
            'pool_total': sum(len(v) for v in POOL.values()),
            'dist': len(dpool),
            'same_road': sum(1 for c in dpool.values() if key_same(rb(c.get('road') or ''), troad)),
            'floor_class': sum(1 for c in dpool.values() if (('套房' in (c.get('lay') or '')) == (want == '套房'))),
        }
        cnt = {'dist': RDIST.get(t['district'], 0), 'road': 0, 'pool_all': sum(len(v) for v in POOL.values())}
        for r in SEL:
            if r['dist'] != t['district']: continue
            if key_same(r.get('road') or '', troad): cnt['road'] += 1
        supply['rent_deals12'] = cnt
        out[grp].append({**{k: t.get(k) for k in ('id', 'city', 'district', 'street', 'addr', 'name', 'typ', 'kind',
                                                  'price', 'ping', 'unit', 'lay', 'ratio', 'med', 'floor', 'age',
                                                  'community', 'url', 'latlng', 'in_range')},
                         'med2': med2, 'n2': len(cs2), 'sale_lv': sale_lv,
                         'sale_cands': cs[:60], 'rent_cands': rcands[:40], 'supply': supply})
    print(grp, len(out[grp]), 'done', flush=True)
json.dump(out, open(f'{B}/match_cy_raw.json', 'w'), ensure_ascii=False)
print('MATCH DONE', n)
