# 5A-1205 報告組裝：第一章公寓＋第二章低公設(直接值)＋實價橋接＋租金＋下架附錄＋信義Ⓢ → final/TXT/KML
import json, os, math, datetime
from collections import Counter

B = os.path.expanduser('~/Task5/data/t5a1205')
TODAY = '2026-12-05'
NEW_CUT = '2026-11-28'

def jl(fp):
    out = []
    try:
        for ln in open(fp, encoding='utf-8'):
            try:
                out.append(json.loads(ln))
            except Exception:
                pass
    except FileNotFoundError:
        pass
    return out

def dist_m(a, b, c, d):
    return math.hypot((a - c) * 111000, (b - d) * 96700)

def med(v):
    v = sorted(v)
    n = len(v)
    return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2

chap = json.load(open(f'{B}/chap_1205.json'))
lvr = json.load(open(f'{B}/lvr_sale_1205.json'))
rents = [r for r in jl(f'{B}/rent_live_pool.jsonl')
         if r.get('kind') in ('分租套房', '獨立套房', '雅房') and (r.get('ping') or 99) <= 10.5 and r.get('lat')]
gone_ids = set(str(i) for i in json.load(open(f'{B}/rep_gone_ids_591.json')))
gone_state = {}
for r in jl(f'{B}/gone_state_0.jsonl'):
    gone_state[str(r['id'])] = r.get('state')
fin1120 = json.load(open(os.path.expanduser('~/Task5/data/t5a/redo1120_final.json')))
old = {}
for g in ('A', 'B', 'B_cut'):
    for x in fin1120.get(g, []):
        old[str(x['id'])] = (g, x)

def real_bridge(s):
    """附近同型實價（250m→500m）：中位單價萬/坪＋案號"""
    apt = (s.get('shape') or '') == '公寓'
    for rad in (250, 500):
        hits = [r for r in lvr if abs(r['lat'] - s['lat']) < 0.006 and abs(r['lng'] - s['lng']) < 0.0068
                and (('公寓' in r['ftype']) == apt) and dist_m(s['lat'], s['lng'], r['lat'], r['lng']) <= rad]
        if len(hits) >= 3:
            ups = [r['upw'] for r in hits if r.get('upw')]
            hits.sort(key=lambda r: r['day'], reverse=True)
            return {'n': len(hits), 'med': round(med(ups), 1), 'rad': rad,
                    'cases': [r['case'] for r in hits[:3]]}
    return None

def rent_ref(s):
    for rad in (300, 600):
        hits = [r for r in rents if dist_m(s['lat'], s['lng'], r['lat'], r['lng']) <= rad]
        if len(hits) >= 3:
            return {'n': len(hits), 'med': int(med([h['rent'] for h in hits])), 'rad': rad}
    return None

def enrich(s):
    s['real'] = real_bridge(s)
    s['rent'] = rent_ref(s)
    s['new'] = bool(s.get('posttime')) and str(s['posttime'])[:10] >= NEW_CUT
    return s

A = sorted((enrich(s) for s in chap['A']), key=lambda x: x['up'])
Bk = sorted((enrich(s) for s in chap['B']), key=lambda x: x['up'])

# 附錄一：1120報告下架（591組 235 件覆核）
gone_rows = []
for i, (g, x) in old.items():
    if i in gone_ids:
        st = gone_state.get(i)
        if st is None:
            status = '已下架/刪除'
        elif str(st) == '2':
            status = '仍在售(列表漏抓)'
        else:
            status = '下架(status%s)' % st
        gone_rows.append({'id': i, 'grp': g, 'status': status, 'addr': x.get('addr'), 'sec': x.get('sec'),
                          'price': x.get('price'), 'qz': x.get('qz'), 'unit': x.get('unit'), 'url': x.get('url')})
gone_cnt = Counter(r['status'].split('(')[0] for r in gone_rows)

# 129 件覆核仍在售（1205列表漏抓）→ 用補抓詳情回流重評
import re as _re
live_ids = [r['id'] for r in gone_rows if '仍在售' in r['status']]
det3 = {r['id']: r for r in jl(f'{B}/det_1205_3.jsonl') if r.get('ok')}
hb3 = {}
try:
    import sqlite3
    con3 = sqlite3.connect('file:/mnt/d/h-data/housedb/houses.db?mode=ro', uri=True, timeout=30)
    for sid, at in con3.execute("SELECT source_id, attrs FROM listing WHERE source='591'"):
        try:
            hb3[str(sid)] = json.loads(at or '{}')
        except Exception:
            pass
except Exception:
    pass
Zp = {'Z2': [(25.031537,121.519214),(25.031537,121.537542),(25.025612,121.537542),(25.025612,121.519214)],
      'Z3': [(25.02665466,121.52205063),(25.02456935,121.55288016),(25.01130116,121.53719062)],
      'Z1': [(25.066662,121.517459),(25.066662,121.568273),(25.031537,121.568273),(25.031537,121.514722)]}
def _tri(lat, lng, p):
    (a, b), (c, d), (e, f_) = p
    return (f_-e)*(lat-c) - (b-d)*(lng-e)
def in_poly(lat, lng, p):
    return all(_tri(lat, lng, [p[i], p[(i+1) % len(p)], p[(i+2) % len(p)]]) >= 0 for i in range(len(p))) \
        or all(_tri(lat, lng, [p[i], p[(i+1) % len(p)], p[(i+2) % len(p)]]) <= 0 for i in range(len(p)))
def in_any(lat, lng):
    for zn, p in Zp.items():
        x0, x1 = min(q[0] for q in p), max(q[0] for q in p)
        y0, y1 = min(q[1] for q in p), max(q[1] for q in p)
        if not (x0 - .001 <= lat <= x1 + .001 and y0 - .001 <= lng <= y1 + .001):
            continue
        if zn == 'Z3':
            if in_poly(lat, lng, p):
                return zn
        else:
            return zn
    return None
rejoined = 0
for i in live_ids:
    hid = int(i)
    d3 = det3.get(hid)
    if not d3 or not d3.get('lat') or not in_any(d3['lat'], d3['lng']):
        continue
    g_, x = old[i]
    price = d3.get('price_detail') or x.get('price')
    qz = d3.get('qz') or x.get('qz')
    if not price or not qz:
        continue
    up = price / qz
    mr = _re.search(r'(\d+)房', str(x.get('room') or ''))
    rr = d3.get('rr')
    hb = hb3.get(i) or {}
    if rr and ('%' in rr):
        ratio, src = float(rr.rstrip('%％')), 'page'
    elif hb.get('public_ratio'):
        ratio, src = round(hb['public_ratio'] * 100, 1), 'housedb'
    else:
        ratio, src = None, 'none'
    s = {'id': hid, 'zone': in_any(d3['lat'], d3['lng']), 'price': price, 'up': round(up, 1),
         'qz': qz, 'td': None, 'sec': x.get('sec'), 'name': d3.get('community'),
         'street': x.get('addr'), 'addr': d3.get('addr') or x.get('addr'),
         'shape': d3.get('shape') or x.get('shape'), 'purpose': d3.get('purpose'),
         'age': d3.get('age'), 'floor': d3.get('floor') or x.get('floor'),
         'room': int(mr.group(1)) if mr else 0, 'room_txt': x.get('room'),
         'is_renting': None, 'elev': bool(d3.get('elev_bff')),
         'ratio': ratio, 'ratio_src': src, 'lat': d3['lat'], 'lng': d3['lng'],
         'posttime': None, 'state': 2}
    fl = _re.match(r'(\d+)F', str(s['floor'] or ''))
    s['fl'] = int(fl.group(1)) if fl else None
    okA = (s['shape'] or '') == '公寓' and s['up'] <= 115 and (s['qz'] or 0) >= 20 and s['fl'] and 1 <= s['fl'] <= 3 and price <= 3000
    okB = (s['up'] <= 115 and (s['qz'] or 0) > 15 and (s['room'] or 0) >= 2
           and ratio is not None and src in ('page', 'housedb') and ratio <= 20 and (s['shape'] or '') != '公寓')
    if okA:
        A.append(enrich(s)); rejoined += 1
    elif okB:
        Bk.append(enrich(s)); rejoined += 1
A.sort(key=lambda x: x['up'])
Bk.sort(key=lambda x: x['up'])

# 附錄四：信義Ⓢ（新池 六區 A/B 粗篩）
SY = []
for r in jl(os.path.expanduser('~/Task3/data/sinyi/台北市_sale.jsonl')):
    if r.get('section_name') not in ('中正區', '大同區', '中山區', '松山區', '大安區', '信義區'):
        continue
    try:
        price = float(r.get('price') or 0)
        area = float(r.get('area') or 0)
    except Exception:
        continue
    if not (0 < price <= 3000 and area > 0):
        continue
    up = price / area
    if up > 115:
        continue
    bp = str(r.get('build_purpose') or '')
    if '公寓' in bp and area >= 20:
        SY.append({'id': r.get('code'), 'grp': 'SY-A', 'sec': r.get('section_name'), 'addr': r.get('address'),
                   'area': area, 'price': price, 'up': round(up, 1), 'age': r.get('houseage'), 'url': r.get('url'),
                   'title': (r.get('title') or '')[:38]})
    elif any(k in bp for k in ('大樓', '華廈', '電梯')) and area > 15:
        SY.append({'id': r.get('code'), 'grp': 'SY-B', 'sec': r.get('section_name'), 'addr': r.get('address'),
                   'area': area, 'price': price, 'up': round(up, 1), 'age': r.get('houseage'), 'url': r.get('url'),
                   'title': (r.get('title') or '')[:38]})
SY.sort(key=lambda x: x['up'])

stat = {'date': TODAY, 'pool': 18402, 'inframe': 1544, 'A': len(A), 'B': len(Bk),
        'gone': dict(gone_cnt), 'sy': len(SY), 'rent_pool': len(rents), 'lvr_pool': len(lvr),
        'rejoined': rejoined}

final = {'A': A, 'B': Bk, 'gone': gone_rows, 'SY': SY, 'stat': stat}
json.dump(final, open(f'{B}/final_1205.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(stat, ensure_ascii=False))
