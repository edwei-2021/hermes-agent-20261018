# 任務1114A 步驟2：細分子群統計 + 591 待售 3km 比較 + 摘要輸出
import json, math, os, statistics as st, sys
sys.path.insert(0, os.path.expanduser('~/.hermes/skills/tw-auction-property-scan/scripts'))
from door_geo import DoorDB

D = os.path.expanduser('~/Task5/data/t5a/p1114a')
data = json.load(open(D + '/lvr1114a.json'))
def med(xs): return round(st.median(xs), 1) if xs else None
def q(xs, p):
    if not xs: return None
    s = sorted(xs); i = (len(s)-1)*p; lo = int(i); hi = min(lo+1, len(s)-1)
    return round(s[lo] + (s[hi]-s[lo])*(i-lo), 1)

def roc_ym(s):  # '1140624'/'114/06/24' → (西元,月)
    s = str(s or '').replace('/', '')
    if len(s) >= 6:
        try:
            y = int(s[:3]); m = int(s[3:5])
            return (y + 1911, m)
        except Exception:
            return None
    return None

def cur(dstr):  # 近12月：2025/11 起
    ym = roc_ym(dstr)
    return bool(ym) and ym >= (2025, 11)

def top_floor(r):
    try:
        f = int(str(r['floor']).split('/')[0]); t = int(str(r['floors']).split('/')[1])
        return f >= t - 1
    except Exception:
        CN = {'零':0,'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'十':10}
        def cn2int(s):
            s = str(s or '').replace('層','').replace('樓','')
            if s.isdigit(): return int(s)
            if not s or any(c not in CN for c in s): return None
            if '十' in s:
                a, _, b = s.partition('十')
                return (CN.get(a,1) or 1)*10 + (CN.get(b,0) if b else 0)
            return CN.get(s)
        f = cn2int(r['floor']); t = cn2int(r['floors'])
        return f is not None and t is not None and f >= t - 1

out = {}
def bldg_age(r):
    a = r.get('age')
    if isinstance(a, str) and '/' in a:
        try:
            y = int(a.split('/')[0])
            return 2026 - (y + 1911 if y < 100 else y)
        except Exception:
            return None
    if isinstance(a, int):
        return 2026 - a if a > 1900 else a
    return None
for grp in ('A', 'B'):
    for r in data[grp]:
        r['bldg_age'] = bldg_age(r)

# ---- A 新世界 ----
A = data['A']
A_new = [r for r in A if r.get('bldg_age') is not None and 10 <= r['bldg_age'] <= 28]
A_new12 = [r for r in A_new if cur(r['date'])]
out['A_pool3y'] = {'n': len(A), 'unit_med': med([r['unit_wan_ping'] for r in A]), 'price_med': med([r['price_wan'] for r in A])}
out['A_new19'] = {'n': len(A_new), 'unit_med': med([r['unit_wan_ping'] for r in A_new]), 'price_med': med([r['price_wan'] for r in A_new]),
                  'unit_q1': q([r['unit_wan_ping'] for r in A_new], .25), 'unit_q3': q([r['unit_wan_ping'] for r in A_new], .75)}
out['A_new12mo'] = {'n': len(A_new12), 'unit_med': med([r['unit_wan_ping'] for r in A_new12]), 'price_med': med([r['price_wan'] for r in A_new12])}
same = [r for r in data['same_bld'] if r['bld_ping'] and r['unit_wan_ping']]
same12 = [r for r in same if cur(r['date'])]
out['A_same'] = {'n': len(same), 'unit_med': med([r['unit_wan_ping'] for r in same]), 'price_med': med([r['price_wan'] for r in same]),
                 'n12': len(same12), 'unit_med12': med([r['unit_wan_ping'] for r in same12]), 'price_med12': med([r['price_wan'] for r in same12]),
                 'rows': sorted(same, key=lambda r: r['date'] or '', reverse=True)[:12]}
# ---- B 芝蘭 ----
B = data['B']
B_old = [r for r in B if r.get('age') and r['age'] >= 33]
B_old12 = [r for r in B_old if cur(r['date'])]
B_top = [r for r in B_old if top_floor(r)]
out['B_pool3y'] = {'n': len(B), 'unit_med': med([r['unit_wan_ping'] for r in B]), 'price_med': med([r['price_wan'] for r in B])}
out['B_old'] = {'n': len(B_old), 'unit_med': med([r['unit_wan_ping'] for r in B_old]), 'price_med': med([r['price_wan'] for r in B_old]),
                'unit_q1': q([r['unit_wan_ping'] for r in B_old], .25), 'unit_q3': q([r['unit_wan_ping'] for r in B_old], .75)}
out['B_old12mo'] = {'n': len(B_old12), 'unit_med': med([r['unit_wan_ping'] for r in B_old12]), 'price_med': med([r['price_wan'] for r in B_old12])}
out['B_topfl'] = {'n': len(B_top), 'unit_med': med([r['unit_wan_ping'] for r in B_top]), 'price_med': med([r['price_wan'] for r in B_top])}

# ---- 591 待售 3km ----
def hav(la1, lo1, la2, lo2):
    R = 6371.0
    p1, p2 = math.radians(la1), math.radians(la2)
    dp, dl = math.radians(la2-la1), math.radians(lo2-lo1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(a))

db = DoorDB('/mnt/d/h-data/geo/door_taipei.db')
gc = {}
def geo(a):
    if a not in gc: gc[a] = db.geo(a)
    return gc[a]
def norm(s):
    return (s or '').translate(str.maketrans('０１２３４５６７８９號巷弄樓臺段', '0123456789号巷弄楼台段'))

CENT = {'A': (25.03204, 121.56265, {'信義區','大安區','松山區','中山區','中正區','文山區','內湖區'}, 12, 30, None, None),
        'B': (25.05271, 121.55920, {'松山區','中山區','大安區','信義區','內湖區','中正區'}, 38, 70, 33, 6)}
pool = {}
for f in ('台北市_1113.jsonl', '台北市.jsonl'):
    p = os.path.expanduser(f'~/Task5/data/t5a/{f}')
    if not os.path.exists(p): continue
    for ln in open(p, encoding='utf-8'):
        d = json.loads(ln)
        hid = str(d.get('houseid'))
        if hid not in pool: pool[hid] = d
print('pool n', len(pool))
sells = {'A': [], 'B': []}
for k, (clat, clon, near, pmin, pmax, aget, fmin) in CENT.items():
    for d in pool.values():
        if (d.get('section_name') or '') not in near: continue
        shape = d.get('shape_name') or ''
        if not any(t in shape for t in ('大樓', '华厦', '華廈', '公寓', '電梯大樓')): continue
        try:
            price = float(d['price'])
            area = float(d['area'])
        except Exception:
            continue
        if not (pmin <= area <= pmax): continue
        if aget is not None:
            try:
                ha = int(str(d.get('houseage')))
                if ha < aget: continue
            except Exception:
                continue
        addr = norm((d.get('section_name') or '') + (d.get('address') or ''))
        if not addr.startswith('台北市'): addr = '台北市' + addr
        g = geo(addr)
        if not g: continue
        dk = hav(clat, clon, g[0], g[1])
        if dk > 3.0: continue
        unit = price / area  # 萬/萬坪 → 萬/坪 (price 單位=萬)
        sells[k].append({'id': d.get('houseid'), 'addr': d.get('address'), 'shape': shape, 'price': price,
                         'area': round(area, 1), 'unit': round(unit, 1), 'floor': d.get('floor'),
                         'age': d.get('houseage'), 'dgeo': round(dk, 2), 'title': (d.get('title') or '')[:36]})
    # 防呆：每坪合理範圍 5~300 萬
    sells[k] = [s for s in sells[k] if 5 <= s['unit'] <= 300]
    json.dump(sells[k], open(D + f'/sell1114a_{k}.json', 'w'), ensure_ascii=False, indent=0)
    units = [s['unit'] for s in sells[k]]
    prices = [s['price'] for s in sells[k]]
    out[f'{k}_sell'] = {'n': len(sells[k]), 'unit_med': med(units), 'price_med': med(prices),
                        'unit_q1': q(units, .25), 'unit_q3': q(units, .75),
                        'top5': sorted(sells[k], key=lambda s: s['unit'])[:5]}
print(json.dumps(out, ensure_ascii=False, indent=1)[:3000])
json.dump(out, open(D + '/stats1114a.json', 'w'), ensure_ascii=False, indent=1)
print('STATS_DONE')
