# 任務5B 步驟4：第三區域坐標過濾＋章節初篩（ch1 一般公寓 ≥18坪無電梯；ch3 電梯 >15坪；均 ≥2房、≤3500萬）
import json, os, collections
OUT = os.path.expanduser('~/Task5B/data/t5b')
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

cand = {c['id']: c for c in json.load(open(OUT + '/cand5b.json'))}
det = {}
for ln_f in os.listdir(OUT):
    if ln_f.startswith('det_5b_') and ln_f.endswith('.jsonl'):
        for ln in open(f'{OUT}/{ln_f}', encoding='utf-8'):
            try:
                r = json.loads(ln)
                if r.get('ok'): det[r['id']] = r
            except Exception: pass
print('cand', len(cand), 'det', len(det))

out, excl, stats = [], [], collections.Counter()
def ex(c, d, reason):
    excl.append({'id': c['id'], 'price': c.get('price'), 'qz': (d or {}).get('qz'),
                 'sec': c.get('sec'), 'reason': reason})

for cid, c in cand.items():
    d = det.get(cid)
    if not d:
        stats['無詳情'] += 1
        continue
    shape = (d.get('shape') or c.get('shape') or '').strip()
    if not any(k in shape for k in ('公寓', '華廈', '大樓')):
        stats['形態不符'] += 1; ex(c, d, f'形態={shape}'); continue
    price = d.get('price_detail') or c.get('price') or 0
    if not (0 < price <= 3500):
        stats['價格不符'] += 1; ex(c, d, f'價格={price}'); continue
    if d.get('state') not in (None, 1):
        stats['下架狀態'] += 1; ex(c, d, f'state={d.get("state")}'); continue
    lat, lng = d.get('lat'), d.get('lng')
    if not (lat and lng):
        stats['無坐標'] += 1; ex(c, d, '無坐標'); continue
    if not in_poly(lng, lat, [(x[1], x[0]) for x in Z3]):
        stats['不在第三區域'] += 1
        continue  # 量太大不入帳，僅計數
    qz = d.get('qz')
    if not qz:
        stats['無權狀坪數'] += 1; ex(c, d, '無權狀坪數'); continue
    elev = 'yes' if (shape.startswith('電梯') or str(d.get('elev_bff') or '') in ('有', '1', '是', 'True', 'true')) else 'unknown'
    room = c.get('room')
    rec = {'id': cid, 'price': price, 'qz': qz, 'td': d.get('td'),
           'td_missing': d.get('td_missing', False),
           'unit': round(price / qz, 2), 'shape': shape, 'floor': d.get('floor') or '',
           'age': d.get('age') or '', 'addr': d.get('addr') or c.get('addr') or '',
           'name': d.get('community') or c.get('name') or '', 'sec': c.get('sec'),
           'elev': elev, 'room': room, 'lat': lat, 'lng': lng,
           'purpose': d.get('purpose') or '', 'is_renting': d.get('is_renting') or '',
           'title': c.get('title') or '',
           'latlng': [lat, lng]}
    if re.match(r'^\d+房', str(room or '')) and int(re.match(r'^(\d+)房', str(room)).group(1)) < 2:
        stats['1房排除'] += 1; ex(c, d, '1房'); continue
    if elev == 'yes':
        if not (qz > 15):
            stats['電梯章權狀≤15'] += 1; ex(c, d, f'電梯・權狀{qz}≤15'); continue
        rec['chap'] = 'ch3'
    else:
        if '公寓' not in shape:
            stats['無電梯非公寓'] += 1; ex(c, d, f'非電梯・形態={shape}'); continue
        if not (qz >= 18):
            stats['一般章權狀<18'] += 1; ex(c, d, f'一般・權狀{qz}<18'); continue
        rec['chap'] = 'ch1'
    out.append(rec)

# 去重：①同坐標(小數3位)＋同價格＋同權狀 ②路段(去門牌)+樓層+價格+權狀round0.1 ③同價＋權狀±0.2＋pin<200m（跨仲介複掛）
import math as _m

def _pin_d(a, b):
    if not (a.get('lat') and b.get('lat')):
        return 9e9
    return _m.hypot((a['lat'] - b['lat']) * 111000, (a['lng'] - b['lng']) * 111000 * _m.cos(_m.radians(a['lat'])))

def _road(a):
    import re as _re
    return _re.sub(r'(?:之?\d+號.*)?$', '', a or '')

seen = {}
dedup = []
excl_dup = []

def _dupkey_hits(x):
    """回傳與已保留清單同件的既有件（規則②或③）或 None"""
    for w in dedup:
        if w['price'] != x['price']:
            continue
        same_qz = abs(w['qz'] - x['qz']) <= 0.2
        if not same_qz:
            continue
        if (w.get('sec'), _road(w.get('addr')), w.get('floor')) == (x.get('sec'), _road(x.get('addr')), x.get('floor')):
            return w
        if _pin_d(w, x) < 200:
            return w
    return None

for x in sorted(out, key=lambda v: (v['unit'], v['id'])):
    key = (round(x['lat'], 3), round(x['lng'], 3), x['price'], x['qz'])
    key2 = (x['name'], x['floor'], x['price'], x['qz'])
    k = key if (x['name'] == '' and x['floor'] == '') else key2
    prev = seen.get(k) if k in seen else None
    if prev is None:
        prev = _dupkey_hits(x)
    if prev is not None and x['id'] != prev['id']:
        stats['複掛去重'] += 1
        excl.append({'id': x['id'], 'price': x['price'], 'qz': x['qz'], 'sec': x.get('sec'),
                     'reason': f'複掛（與 5B-{prev["id"]} 同件）'})
        continue
    seen[k] = x
    dedup.append(x)
out = dedup

# 法拍線索：標題含 # 或法拍字樣 → 先全數記帳（步驟6 逐件查證）
import re
AUCRE = re.compile(r'法拍|拍賣|法院|查封|強制執行|金拍|銀拍')
auc_lead = [x for x in out if ('#' in (x.get('title') or '')) or AUCRE.search(x.get('title') or '')]
json.dump(out, open(OUT + '/sel5b_raw.json', 'w'), ensure_ascii=False, indent=1)
json.dump(excl, open(OUT + '/excl5b.json', 'w'), ensure_ascii=False, indent=1)
json.dump([{'id': x['id'], 'title': x['title']} for x in auc_lead],
          open(OUT + '/auc_lead5b.json', 'w'), ensure_ascii=False, indent=1)
print('sel5b_raw:', len(out), collections.Counter(x['chap'] for x in out))
print('stats:', dict(stats))
print('法拍線索(標題):', len(auc_lead), [x['id'] for x in auc_lead])
