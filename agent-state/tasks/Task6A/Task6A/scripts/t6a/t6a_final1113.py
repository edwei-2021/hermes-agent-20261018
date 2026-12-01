# 任務6A 步驟5：彙整三清單（在售公寓 / 出租 / 套房）→ final_6a_1113.json
import json, math, os, re, sys
sys.path.insert(0, os.path.expanduser('~/.hermes/scripts'))
from unit_guard import unit_wan

D = os.path.expanduser('~/Task6A/data/t6a')
c0 = json.load(open(D + '/center.json'))
CLAT, CLON = c0['lat'], c0['lng']
CENTER_ID = '21207819'

def hav(la1, lo1, la2, lo2):
    R = 6371.0
    p1, p2 = math.radians(la1), math.radians(la2)
    dp, dl = math.radians(la2-la1), math.radians(lo2-lo1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(a))

CN = {'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'十':10}
def rooms(s):
    s = s or ''
    m = re.search(r'(\d+)\s*房', s)
    if m: return int(m.group(1))
    m = re.search(r'([一二三四五六七八九十])房', s)
    if m: return CN.get(m.group(1))
    return None

# ---- 在售公寓 ----
pool = {}
with open(D + '/台北市_sale_6A1113.jsonl') as f:
    for line in f:
        r = json.loads(line)
        pool[str(r.get('houseid'))] = r
sale = []
seen = set()
with open(D + '/det_sale_6a.jsonl') as f:
    for line in f:
        try: d = json.loads(line)
        except Exception: continue
        i = str(d.get('id'))
        if i in seen or not d.get('ok') or not d.get('lat'): continue
        seen.add(i)
        if d.get('shape') != '公寓': continue
        if d.get('bff_status') not in (None, 0): continue
        dist_km = hav(CLAT, CLON, d['lat'], d['lng'])
        if dist_km > 3.0: continue
        pl = pool.get(i) or {}
        price = pl.get('price') or d.get('price_detail') or 0  # 11-13：掛牌快照現價優先
        if not price: continue
        if not (1200 <= price <= 3700): continue  # Ed 11-13：>3700 或 <1200 排除
        qz = d.get('qz') or 0
        if qz and not (15 <= qz <= 40): continue  # Ed 11-13：公寓 <15 或 >40 坪排除
        title = str(d.get('title') or pl.get('title') or '')
        if re.search(r'法拍|查封|拍卖|拍卖程序', title): continue
        roomtxt = str(pl.get('room') or '') + ' ' + title
        rm = rooms(roomtxt)
        if rm is not None and rm < 2: continue
        unit = None
        if qz and qz > 1:
            unit = round(price/qz, 2)
            unit_wan(unit)  # 尺度防呆
        td = d.get('td') or 0
        sale.append({
            'id': i, 'title': title[:40], 'addr': d.get('addr') or pl.get('address') or '',
            'district': (d.get('addr') or pl.get('address') or '')[:9],
            'community': pl.get('community_name') or '', 'floor': d.get('floor') or '',
            'age': d.get('age') or '', 'qz': qz, 'price': price, 'unit': unit,
            'td': td, 'land_unit': round(price/td, 1) if td and td > 0.3 else None,
            'layout': str(pl.get('room') or ''), 'rooms': rm,
            'dgeo': round(dist_km, 2), 'is_center': i == CENTER_ID,
            'unknown_room': rm is None, 'qz_unknown': not qz,
        })
# 中心件旁檔：掃描快照後重掛而漏抓時，以掛牌頁渲染資料補列
import os.path as _op
cpath = D + '/center_row_6a.json'
if _op.exists(cpath):
    cr = json.load(open(cpath))
    if not any(str(x['id']) == str(cr['id']) for x in sale):
        sale.append(cr)
        print('中心件以旁檔補列:', cr['id'])
sale.sort(key=lambda x: (x['unit'] is None, x['unit'] if x['unit'] else 9e9))

# ---- 出租（整層≥2房）＋套房 ----
def rent_final(cands, need2):
    out = []
    for r in cands:
        dg = r.get('_dgeo')
        if dg is None or dg > 3.0: continue
        rent = float(r.get('rent') or 0)
        if rent <= 0: continue
        rm = rooms(r.get('layout') or r.get('title') or '')
        if need2 and rm is not None and rm < 2: continue
        ping = float(r.get('ping') or 0)
        if need2:
            if ping and not (15 <= ping <= 40): continue  # Ed 11-13：出租公寓 <15 或 >40 坪排除
        else:
            if ping and ping > 10: continue  # Ed 11-13：套房 >10 坪排除
        up = round(rent/ping, 0) if ping >= 1 else None
        out.append({'id': r['id'], 'type': r.get('type'), 'addr': r.get('sec_addr') or r.get('addr_raw'),
                    'rent': int(rent), 'ping': ping, 'up': up,
                    'floor': f"{r.get('floor','')}/{r.get('floor_total','')}樓" if r.get('floor') else '',
                    'layout': r.get('layout') or '', 'kind': str(r.get('kind')),
                    'dgeo': round(dg, 2), 'glvl': r.get('_glvl'), 'unknown_room': rm is None, 'qz_unknown': not qz,
                    'elevator': r.get('elevator'), 'ping_unknown': not ping})
    out.sort(key=lambda x: (x['up'] is None, x['up'] if x['up'] else 9e9))
    return out

cr = json.load(open(D + '/cands_rent_1113.json'))
cs = json.load(open(D + '/cands_suite_1113.json'))
rent = rent_final(cr, need2=True)
suite = rent_final(cs, need2=False)

json.dump({'sale': sale, 'rent': rent, 'suite': suite}, open(D + '/final_6a_1113.json', 'w'), ensure_ascii=False, indent=1)
print('【篩選後】在售公寓3km:', len(sale), '| 其中房型未知待核:', sum(1 for x in sale if x['unknown_room']))
print('整層出租3km(≥2房):', len(rent), '| 套房3km:', len(suite))
if sale:
    print('每坪範圍:', min(x['unit'] for x in sale if x['unit']), '~', max(x['unit'] for x in sale if x['unit']))
    print('中心件:', [ (x['id'], x['price'], x['qz'], x['unit']) for x in sale if x['is_center'] ])
