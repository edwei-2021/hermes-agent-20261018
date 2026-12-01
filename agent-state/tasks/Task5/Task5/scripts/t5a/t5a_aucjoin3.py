# 34 件法拍全量三區域判定（修正多邊形座標方向；API 座標正典，無座標者標記）
import json
B = '/home/kevin/Task5/data/t5a'
ZONES = [('第1區域', [(25.066662, 121.517459), (25.066662, 121.568273), (25.031537, 121.568273), (25.031537, 121.514722)]),
         ('第2區域', [(25.031537, 121.519214), (25.031537, 121.537542), (25.025612, 121.537542), (25.025612, 121.519214)]),
         ('第3區域', [(25.02665466, 121.52205063), (25.02456935, 121.55288016), (25.01130116, 121.53719062)])]

def inp(pt, poly):
    x, y = pt; ins = False; n = len(poly); j = n - 1
    for i in range(n):
        xi, yi = poly[i]; xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
            ins = not ins
        j = i
    return ins

raw = open(B + '/_auc_tp.json').read(); te = []
for ln in raw.splitlines():
    if ln.startswith('data:'):
        te = json.loads(json.loads(ln[5:])['result']['content'][0]['text'])['items']; break
d14 = json.load(open('/home/kevin/.hermes/data/auction_raw/台北市_house.json'))['items']
bl = {it['lot_key']: it for it in te}
for it in d14:
    if it['lot_key'] in bl and it.get('lat'):
        bl[it['lot_key']].update(lat=it['lat'], lng=it['lng'])
out, nomatch = [], []
for it in bl.values():
    lat, lng = it.get('lat'), it.get('lng')
    addr = (it.get('address_norm') or it.get('address_raw') or '').strip()
    case = f"{it.get('court','')} {it.get('case_year')}年度{it.get('case_word')}字第{it.get('case_no')}號" + \
           (f"({it['batch_no']}筆)" if it.get('batch_no') else '')
    if lat is None:
        nomatch.append({'addr': addr or it['lot_key'], 'fp': round((it.get('floor_price') or 0) / 10000), 'full': it.get('is_full')})
        continue
    zs = [nm for nm, P in ZONES if inp((lng, lat), [(b, a) for a, b in P])]
    fp = round((it.get('floor_price') or 0) / 10000)
    rec = dict(lot=it['lot_key'], addr=addr, fp=fp, full=it.get('is_full'), land_share=it.get('land_share'),
               date=it.get('sale_date'), rnd=it.get('sale_round'), deliver=(it.get('delivery') or {}).get('label'),
               flags=(it.get('delivery') or {}).get('flags'), building=it.get('building_desc'),
               ping=it.get('main_area_ping') or it.get('house_area_ping'), market=it.get('market_ping'),
               case=case, zones=zs, lat=lat, lng=lng)
    out.append(rec)
    if zs:
        print(f"★區內 {addr[:34]:<36} {fp}萬 full={rec['full']} share={rec['land_share']} {rec['deliver']} {','.join(zs)}")
json.dump(out, open(B + '/auc34_zone.json', 'w'), ensure_ascii=False, indent=1)
inzone = [r for r in out if r['zones']]
print(f"\n全量 {len(bl)} 件；區內 {len(inzone)}；無座標 {len(nomatch)}: {nomatch}")
print('區內且底價≤3000萬:')
for r in sorted([r for r in inzone if r['fp'] <= 3000], key=lambda r: r['fp']):
    print(' ', r['addr'], r['fp'], '萬', '全部' if r['full'] else f"持分{r['land_share']}", r['date'], r['deliver'], r['building'])
