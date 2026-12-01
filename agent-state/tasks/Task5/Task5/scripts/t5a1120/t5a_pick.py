# 任務5A 步驟4：座標圈選（三區域多邊形）＋公寓覆核＋去重＋連鎖歸組排序
# 座標正典：詳情頁 pin 優先，無 pin 用 DoorDB 門牌定位；仍失敗→覆核清單不靜默丟棄
import json, os, sys, re
from collections import Counter, defaultdict
sys.path.insert(0, os.path.expanduser('~/.hermes/skills/tw-auction-property-scan/scripts'))
sys.path.insert(0, os.path.expanduser('~/Task3/scripts/d3r'))
from door_geo import DoorDB

OUT = os.path.expanduser('~/Task5/data/t5a1120')
GEOC = DoorDB()

# ---- 三區域（Ed 給的四/三頂點，西邊可能不垂直→一律多邊形射線法）----
Z1 = [(25.066662, 121.517459), (25.066662, 121.568273), (25.031537, 121.568273), (25.031537, 121.514722)]
Z2 = [(25.031537, 121.519214), (25.031537, 121.537542), (25.025612, 121.537542), (25.025612, 121.519214)]
Z3 = [(25.02665466, 121.52205063), (25.02456935, 121.55288016), (25.01130116, 121.53719062)]
ZONES = [('第1區域', Z1), ('第2區域', Z2), ('第3區域', Z3)]

def in_poly(pt, poly):
    x, y = pt; inside = False; n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xin = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < xin: inside = not inside
    return inside

def zone_of(lat, lng):
    zs = [nm for nm, P in ZONES if in_poly((lng, lat), [(b, a) for a, b in P])]  # (x=lng,y=lat)
    return zs  # 可多區（邊界重疊時全標）

# ---- 讀入 ----
cand = {c['id']: c for c in json.load(open(f'{OUT}/cand.json'))}
GEOCHK = {r['id']: r for r in map(json.loads, open(f'{OUT}/geoc.jsonl', encoding='utf-8'))} if os.path.exists(f'{OUT}/geoc.jsonl') else {}
det = {}
import glob
for fp in sorted(glob.glob(f'{OUT}/det_*.jsonl')):
    for ln in open(fp, encoding='utf-8'):
        try:
            r = json.loads(ln)
            if r.get('ok'): det[r['id']] = r
        except Exception: pass

audit = Counter(); items = []; review_nogeo = []
ELEV = {}
if os.path.exists(f'{OUT}/elev.jsonl'):
    for ln in open(f'{OUT}/elev.jsonl', encoding='utf-8'):
        try:
            r = json.loads(ln)
            if r.get('ok'): ELEV[r['id']] = r
        except Exception: pass
for cid, c in cand.items():
    d = det.get(cid)
    if not d: audit['詳情失敗'] += 1; continue
    if d.get('off_shelf'): audit['已下架'] += 1; continue
    if d.get('reserved'): audit['已收訂/已售'] += 1; continue
    if d.get('state') not in (None, 1): audit[f"狀態{d.get('state')}"] += 1; continue
    shape = d.get('shape') or ''
    if shape and shape != '公寓': audit[f'詳情形態={shape}'] += 1; continue
    # Ed 11-09 確認剔除：車位（名稱線索）與 ≤8坪 小持分/分割份额；11-09 補：平面位/坡道/機械位等變體
    nm_ = f"{d.get('community') or ''}{c.get('name') or ''}"
    if re.search(r'車位|平面位|坡道|機械位|汽車位|機車位', nm_): audit['車位'] += 1; continue
    # 電梯覆核（無電梯公寓）
    elev = ''
    if d.get('elev_bff'): elev = str(d['elev_bff'])
    elif d.get('elev_html') and ('有電梯' in d['elev_html'] or '電梯:有' in d['elev_html'] or '電梯：有' in d['elev_html']): elev = '有'
    tags = ' '.join(str(t) for t in (c.get('tag') or []))
    if '電梯' in tags: elev = elev or '有'
    if elev and ('無' not in elev): audit['有電梯(誤標)'] += 1; continue
    # HTML 覆核結果（t5a_elev.py，僅對入選件跑過）
    e = ELEV.get(cid)
    if e:
        if e.get('off_shelf') or e.get('sold'): audit['HTML已下架/售出'] += 1; continue
        if e.get('reserved'): audit['HTML已收訂'] += 1; continue
        ec = e.get('elev_ctx') or ''
        if ec and '無電梯' not in ec: audit['HTML證實有電梯'] += 1; continue
        if e.get('posttime'): d['posttime'] = e['posttime']
    # 樓層
    fl = fl_tot = None
    m = re.match(r'\s*(\d+)\s*/\s*(\d+)', d.get('floor') or c.get('floor') or '')
    if m: fl, fl_tot = int(m.group(1)), int(m.group(2))
    if fl_tot and fl_tot > 10: audit['總層數>10'] += 1; continue
    # 坪數正典＝詳情 hid_area
    qz = d.get('qz')
    if not qz: audit['無權狀坪數'] += 1; continue
    if qz <= 8: audit['≤8坪小持分'] += 1; continue
    # 價格（詳情為準，無則列表）
    price = d.get('price_detail') or c['price']
    try: price = float(price)
    except Exception: price = c['price']
    if not (0 < price <= 3000): audit['詳情價格>3000萬'] += 1; continue
    # 座標
    xy = None; lv = ''
    if d.get('lat') and d.get('lng'):
        xy, lv = (d['lat'], d['lng']), 'pin'
    else:
        addr = f"台北市{c['district']}{d.get('addr') or c['address']}"
        g = GEOC.geo(addr) if c['address'] or d.get('addr') else None
        if g: xy, lv = (g[0], g[1]), '門牌'
    if not xy:
        review_nogeo.append(cid); audit['定位失敗'] += 1; continue
    zs = zone_of(*xy)
    if not zs: audit['不在三區域內'] += 1; continue
    # pin 誠實性覆核（Ed 11-09 珠海路假 pin 教訓）：地址定位與 pin 距離>2km→採地址重圈
    gr = GEOCHK.get(cid)
    if gr and gr.get('ok') and gr.get('d_m') is not None and gr['d_m'] > 2000:
        zs2 = zone_of(*gr['addr_geo'])
        audit[f"pin位移{gr['d_m']}m"[:12]] += 1
        if not zs2: audit['pin偽裝(地址在區域外)'] += 1; continue
        xy, lv, zs = gr['addr_geo'], f"地址再判定(原pin位移{gr['d_m']}m)", zs2
    elif gr and not gr.get('ok'):
        lv = lv + '·地址未驗證'
    unit = round(price * 10000 / qz)
    td = d.get('td')
    items.append({'id': cid, 'price': price, 'qz': qz, 'unit': unit,
                  'td': td, 'td_unit': round(price * 10000 / td) if td else None,
                  'district': c['district'], 'addr': d.get('addr') or c['address'],
                  'name': d.get('community') or c['name'], 'floor': d.get('floor') or c.get('floor'),
                  'age': d.get('age') or '', 'latlng': [xy[0], xy[1]], 'geolv': lv,
                  'zones': zs, 'url': f'https://sale.591.com.tw/home/house/detail/2/{cid}.html',
                  'posttime': d.get('posttime') or '', 'elev': '無' if not elev else elev})

# ---- 同實體複掛去重：行政區+地址正規+價格+坪數 ----
groups = defaultdict(list)
for x in items:
    key = (x['district'], re.sub(r'[^\w一-鿿]', '', x['addr']), x['price'], x['qz'])
    groups[key].append(x)
final = []; dupn = 0
for k, g in groups.items():
    g.sort(key=lambda z: z['id'])
    base = g[0]
    if len(g) > 1:
        base['dup_ids'] = [z['id'] for z in g[1:]]
        dupn += len(g) - 1
    final.append(base)
audit['複掛合併'] = dupn

# ---- 排序：每坪低→高，相鄰差≤3萬連鎖歸帶，帶內總價低→高 ----
final.sort(key=lambda z: (z['unit'], z['price']))
band = 0; prev = None
for x in final:
    if prev is not None and x['unit'] - prev > 30000: band += 1
    x['band'] = band + 1; prev = x['unit']
out = []
for b in sorted({x['band'] for x in final}):
    grp = sorted([x for x in final if x['band'] == b], key=lambda z: z['price'])
    for i, x in enumerate(grp):
        x['band_rank'] = i + 1
        out.append(x)

json.dump(out, open(f'{OUT}/final.json', 'w'), ensure_ascii=False, indent=1)
json.dump({'audit': dict(audit), 'review_nogeo': review_nogeo,
           'in_pool': len(cand), 'fetched_ok': len(det), 'final': len(out)},
          open(f'{OUT}/audit.json', 'w'), ensure_ascii=False, indent=1)
print('池', len(cand), '詳情ok', len(det), '入圍', len(out), '定位失敗覆核', len(review_nogeo))
print('排除:', dict(audit))
print('帶數:', max((x['band'] for x in out), default=0))
for x in out[:40]:
    tdu = f"{x['td_unit']}元/土坪" if x.get('td_unit') else '無持分'
    print(f"帶{x['band']}.{x['band_rank']} {x['unit']}元/坪 {tdu} {x['price']}萬 {x['qz']}坪 土{x.get('td')}坪 {x['district']} {x['addr'][:24]} {x['floor']} {','.join(x['zones'])}")
