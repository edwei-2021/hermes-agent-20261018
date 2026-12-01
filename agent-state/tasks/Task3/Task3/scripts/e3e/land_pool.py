# 任務3E：lvr 土地實價（鳳山+前鎮）DoorDB 門牌級定位 → 中心5km 圈 → 依道路分組池
import json, os, sys, pickle, math
sys.path.insert(0, os.path.expanduser('~/.hermes/skills/tw-auction-property-scan/scripts'))
from door_geo import DoorDB

CTR = (22.5887735, 120.326239)  # 鳳山區自強一路119巷 (20869976)
R = 5.0
OUT = os.path.expanduser('~/Task3/data/e3e/land5k.json')
os.makedirs(os.path.dirname(OUT), exist_ok=True)

def hav(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2-la1)/2)**2 + math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return 2*6371*math.asin(math.sqrt(h))

H, L = pickle.load(open(os.path.expanduser('~/.hermes/cache/lvr/lvr_ks.pkl'), 'rb'))
db = DoorDB()
rows, geoed = [], {}
cand = [x for x in L if x.get('_dist') in ('鳳山區', '前鎮區')]
print('cand', len(cand))
for x in cand:
    addr = (x.get('土地位置建物門牌') or '').replace(' ', '')
    if not addr:
        continue
    full = addr if addr.startswith('高雄') else '高雄市' + addr
    if full in geoed:
        pt = geoed[full]
    else:
        try:
            g = db.geo(full)
        except Exception:
            g = None
        geoed[full] = g
        pt = g
        if len(geoed) % 200 == 0:
            print('geo', len(geoed), flush=True)
    if not pt:
        continue
    km = hav(CTR, (pt[0], pt[1]))
    if km > R:
        continue
    sqm = float(x.get('土地移轉總面積平方公尺') or 0)
    ping = round(sqm / 3.3057855, 2)
    total = int(x.get('總價元') or 0)
    if ping <= 0 or total <= 0:
        continue
    unit = round(total / ping)  # 元/坪
    use = (x.get('都市土地使用分區') or '').strip() or (x.get('非都市土地使用編定') or '').strip()
    rows.append({'addr': full, 'dist': x['_dist'], 'road': x.get('_road') or '',
                 'date': str(x.get('_date') or x.get('交易年月日') or ''), 'km': round(km, 2),
                 'lat': round(pt[0], 6), 'lng': round(pt[1], 6),
                 'ping': ping, 'total': total, 'unit': unit, 'use': use,
                 'note': (x.get('備註') or '')[:60], 'id': x.get('編號') or ''})
rows.sort(key=lambda r: r['km'])
json.dump(rows, open(OUT, 'w'), ensure_ascii=False)
hit = sum(1 for r in rows)
print('5km 土地實價', hit, '筆 / geo 成功率', len([v for v in geoed.values() if v]), '/', len(geoed))
