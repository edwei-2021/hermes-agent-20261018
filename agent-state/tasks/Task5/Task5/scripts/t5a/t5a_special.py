# 任務5A v6.1：特殊指定加錄（Ed 11-12 口徑：第二區域＋5、第三區域＋10，每坪最便宜，獨立第二章）
# 從 final.json 現行入圍池挑；跨區重疊件優先歸第二區域，第三區域順延補足；編號沿用永久ID
import json, os
OUT = os.path.expanduser('~/Task5/data/t5a')
final = json.load(open(f'{OUT}/final.json'))

def cheapest(zone, n, skip):
    cand = [x for x in final if zone in x['zones'] and x['id'] not in skip]
    cand.sort(key=lambda z: (z['unit'], z['price'], z['id']))
    return cand[:n]

skip = set()
z2 = cheapest('第2區域', 5, skip)
skip |= {x['id'] for x in z2}
z3 = cheapest('第3區域', 10, skip)
json.dump({'Z2': [x['id'] for x in z2], 'Z3': [x['id'] for x in z3]},
          open(f'{OUT}/special.json', 'w'))
for tag, lst in (('第二區域加錄', z2), ('第三區域加錄', z3)):
    print(f'== {tag} ==')
    for i, x in enumerate(lst, 1):
        print(f"{i:>2}. #{x['id']} {x['unit']}元/坪 {x['price']}萬 {x['qz']}坪 "
              f"{x['district']} {x['addr'][:22]} {x['floor']} {x['name'][:14]}")
