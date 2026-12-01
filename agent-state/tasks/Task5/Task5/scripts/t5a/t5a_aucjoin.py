# 任務5A 法拍章交互比對：任務二台北市法拍原始清單 × 三區域×底價≤3000萬×權利全部
import json, re
B = '/home/kevin/Task5/data/t5a'

Z1 = [(25.066662, 121.517459), (25.066662, 121.568273), (25.031537, 121.568273), (25.031537, 121.514722)]
Z2 = [(25.031537, 121.519214), (25.031537, 121.537542), (25.025612, 121.537542), (25.025612, 121.519214)]
Z3 = [(25.02665466, 121.52205063), (25.02456935, 121.55288016), (25.01130116, 121.53719062)]
ZONES = [('第1區域', Z1), ('第2區域', Z2), ('第3區域', Z3)]

def in_poly(pt, poly):
    x, y = pt; inside = False; n = len(poly); j = n - 1
    for i in range(n):
        xi, yi = poly[i]; xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    return inside

d = json.load(open('/home/kevin/.hermes/data/auction_raw/台北市_house.json'))
items = d['items']
print('任務二台北市法拍房屋（在售）:', len(items), '| 清單 total:', d.get('total'))

hits = []
for it in items:
    lat, lng = it.get('lat'), it.get('lng')
    if lat is None or lng is None:
        hits.append({'it': it, 'zones': ['無座標'], 'in': False}); continue
    zs = [nm for nm, P in ZONES if in_poly((lng, lat), P)]
    fp = (it.get('floor_price') or 0) / 10000
    ok_full = it.get('is_full')
    rec = dict(case=f"{it.get('court','')} {it.get('case_year')}年度{it.get('case_word')}字第{it.get('case_no')}號"
               + (f"({it['batch_no']}筆)" if it.get('batch_no') else ''),
               addr=it.get('address_norm') or it.get('address_raw'), fp=round(fp),
               ping=it.get('main_area_ping') or it.get('house_area_ping'),
               date=it.get('sale_date'), until=it.get('apply_until'),
               full=ok_full, land_share=it.get('land_share'),
               deliver=(it.get('delivery') or {}).get('label'),
               flags=(it.get('delivery') or {}).get('flags'),
               zones=zs, lot=it.get('lot_key'), src=it.get('source'),
               market=it.get('market_ping'), lat=lat, lng=lng)
    if zs:
        print(('★區內' if zs else ' 外') , rec['addr'], f"底價{rec['fp']}萬", rec['ping'], '坪', '全部' if ok_full else f"持分{rec['land_share']}", rec['date'], rec['deliver'])
        hits.append({**rec, 'in': True})
json.dump([h for h in hits if h.get('in')], open(B + '/auc_zone_hits.json', 'w'), ensure_ascii=False, indent=1)
print('\n三區域內命中:', sum(1 for h in hits if h.get('in')), '件 → auc_zone_hits.json')
