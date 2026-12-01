# 任務5A v6：小面積電梯章節初篩（cand4 + det_4_* → final5.json，三區域、權狀<18、含電梯線索）
import json, os, collections
OUT = os.path.expanduser('~/Task5/data/t5a')
Z1 = [(25.066662, 121.517459), (25.066662, 121.568273), (25.031537, 121.568273), (25.031537, 121.514722)]
Z2 = [(25.031537, 121.519214), (25.031537, 121.537542), (25.025612, 121.537542), (25.025612, 121.519214)]
Z3 = [(25.02665466, 121.52205063), (25.02456935, 121.55288016), (25.01130116, 121.53719062)]

def in_poly(x, y, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xin = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if xin > x:
                inside = not inside
    return inside

cand = {c['id']: c for c in json.load(open(OUT + '/cand5.json'))}
det = {}
for s in range(6):
    p = OUT + f'/det_{4 if s < 3 else 5}_{s % 3}.jsonl'
    if os.path.exists(p):
        for ln in open(p, encoding='utf-8'):
            try:
                r = json.loads(ln)
                if r.get('ok'):
                    det[r['id']] = r
            except Exception:
                pass
print('cand', len(cand), 'det', len(det))
POLY = {'第1區域': Z1, '第2區域': Z2, '第3區域': Z3}

def zones_of(lat, lng):
    return [z for z, poly in POLY.items()
            if in_poly(lng, lat, [(x[1], x[0]) for x in poly])]

out, stats = [], collections.Counter()
for cid, c in cand.items():
    d = det.get(cid)
    if not d:
        stats['無詳情'] += 1
        continue
    stats['有詳情'] += 1
    shape = (d.get('shape') or c.get('shape') or '').strip()
    if not any(k in shape for k in ('公寓', '華廈', '大樓')):
        stats['形態不符'] += 1
        continue
    qz = d.get('qz')
    if not qz or not (qz > 15):
        stats['權狀不符(≤15或缺)'] += 1
        continue
    price = d.get('price_detail') or c.get('price') or 0
    if not (0 < price <= 3000):
        stats['價格不符'] += 1
        continue
    if d.get('state') not in (None, 1):
        stats['下架狀態'] += 1
        continue
    lat, lng = d.get('lat'), d.get('lng')
    zs = zones_of(lat, lng) if lat and lng else []
    if not zs:
        stats['不在三區域'] += 1
        continue
    elev = 'yes' if (shape.startswith('電梯') or str(d.get('elev_bff') or '') in ('有', '1', '是', 'True', 'true')) else 'unknown'
    room = c.get('room')
    out.append({'id': cid, 'price': price, 'qz': qz, 'td': d.get('td'),
                'td_missing': d.get('td_missing', False),
                'unit': round(price / qz, 3), 'shape': shape, 'floor': d.get('floor') or '',
                'age': d.get('age') or '', 'addr': d.get('addr') or c.get('addr') or '',
                'name': d.get('community') or c.get('name') or '',
                'sec': c.get('sec'), 'zones': zs, 'elev': elev, 'room': room,
                'lat': lat, 'lng': lng, 'purpose': d.get('purpose') or '',
                'is_renting': d.get('is_renting') or ''})
out.sort(key=lambda x: x['unit'])
band, last = 0, None
for x in out:
    if last is None or x['unit'] - last > 3:
        band += 1
        last = x['unit']
    x['band'] = band
cnt = collections.Counter(x['band'] for x in out)
rk = collections.Counter()
for x in sorted(out, key=lambda x: (x['band'], x['price'])):
    rk[x['band']] += 1
    x['band_rank'] = rk[x['band']]
json.dump(out, open(OUT + '/final5.json', 'w'), ensure_ascii=False, indent=1)
print(stats)
print('final5:', len(out), 'bands:', band, 'top30內:', sum(1 for x in out if x['band_rank'] <= 30))
print(collections.Counter(z for x in out for z in x['zones']))
print('elev:', collections.Counter(x['elev'] for x in out))
