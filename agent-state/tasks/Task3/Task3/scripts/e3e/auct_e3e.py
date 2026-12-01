# 任務3E：法拍件（鳳山/前鎮＋town 未知者以地址判定）DoorDB 定位 → 中心5km
import json, os, sys, math, re
sys.path.insert(0, os.path.expanduser('~/.hermes/skills/tw-auction-property-scan/scripts'))
from door_geo import DoorDB
B = os.path.expanduser('~/Task3/data/e3e')
CTR = (22.5887735, 120.326239)
def hav(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2-la1)/2)**2 + math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return 2*6371*math.asin(math.sqrt(h))
W = json.load(open(os.path.expanduser('~/.hermes/data/auction-watch.json')))
items = W['items'] if isinstance(W, dict) else W
db = DoorDB()
out = []
for x in items:
    a = (x.get('addr') or '').replace('臺', '台')
    if not a.startswith('高雄市'):
        continue
    if x.get('town') not in ('鳳山區', '前鎮區', None, '') and x.get('town') is not None:
        # 地址含鳳山/前鎮也收
        if not re.search(r'鳳山|前鎮', a[:12]):
            continue
    full = a if a.startswith('高雄') else '高雄市' + a
    g = db.geo(full)
    out.append({**{k: x.get(k) for k in ('lot_key','kind','town','addr','round','date','floor_price',
                                         'area_ping','unit_ping','delivery','court','share','is_full','n_houses','n_lands','reason')},
                'geo': list(g) if g else None,
                'km': round(hav(CTR, (g[0], g[1])), 2) if g else None})
hit = [x for x in out if x['km'] is not None and x['km'] <= 5.0]
json.dump(out, open(B + '/auction_ks.json', 'w'), ensure_ascii=False)
print('高雄法拍在池', len(out), '| 鳳山/前鎮或地址含', len([x for x in out if x['geo']]), '| 5km內', len(hit))
for x in hit:
    print(' ', x['kind'], x['town'], x['round'], '底', x['floor_price'], x['area_ping'], '坪', x['km'], 'km', x['addr'][:32], x['lot_key'])
nogeo = [x for x in out if not x['geo']]
print('無坐標(地址非門牌型)', len(nogeo))
for x in nogeo[:8]:
    print('  ?', x['town'], x['addr'][:40])
