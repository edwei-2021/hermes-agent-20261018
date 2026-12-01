# 主清單重排帶（剔除套房/瑕疵件後，每坪差 ≤30,000 連鎖重新成帶；帶內依總價）
import json, os, sys
sys.path.insert(0, os.path.expanduser('~/.hermes/scripts'))
from unit_guard import unit_wan, selfcheck_units
B = os.path.expanduser('~/Task5/data/t5a1120')
main = json.load(open(B + '/main.json'))
selfcheck_units(main)
main.sort(key=lambda x: unit_wan(x['unit']))
band = 1
prev = None
for x in main:
    if prev is not None and unit_wan(x['unit']) - prev > 3:
        band += 1
    x['band'] = band
    prev = unit_wan(x['unit'])
rank = {}
for x in main:
    rank[x['band']] = rank.get(x['band'], 0) + 1
    x['band_rank'] = rank[x['band']]
# 帶內依總價排序展示
main.sort(key=lambda x: (x['band'], x['price']))
json.dump(main, open(B + '/main.json', 'w'), ensure_ascii=False)
print(f'{len(main)} 件重排為 {band} 帶；前30名以內件數: {sum(1 for x in main if x["band_rank"] <= 30)}')
