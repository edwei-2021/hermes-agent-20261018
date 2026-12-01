# 主清單複掛再偵測：同價＋同權狀坪＋同樓層＋同屋齡＝同實體（地址巷弄/門牌登錄差異不會影響）
# 群組內保留最早掛牌一件，其餘移入 excluded（理由：同一標的複掛，保留 5A-xxx）
import json, os, re
B = os.path.expanduser('~/Task5/data/t5a1120')
main = json.load(open(B + '/main.json'))
verify = json.load(open(B + '/verify.json'))
excl = json.load(open(B + '/excluded.json'))

from collections import defaultdict
g = defaultdict(list)
for x in main:
    k = (x['price'], str(x['qz']), str(x.get('floor') or ''), str(x.get('age') or ''))
    g[k].append(x)
print('21017702 現居: main?', any(x['id'] == 21017702 for x in main),
      '| verify?', any(x['id'] == 21017702 for x in verify),
      '| excluded?', [e for e in excl if e['id'] == 21017702])

merged = 0
newmain = []
for k, xs in g.items():
    if len(xs) == 1:
        newmain.append(xs[0])
        continue
    xs.sort(key=lambda x: (x.get('posttime') or 9e18, x['id']))
    keep = xs[0]
    newmain.append(keep)
    for d in xs[1:]:
        excl.append({'id': d['id'], 'addr': d['addr'],
                     'why': f"同一標的複掛（同價同坪同樓層同屋齡），保留 5A-{keep['id']}"})
        merged += 1
        print(f"MERGE {d['id']} -> {keep['id']} | {d['price']}萬 {d['qz']}坪 {d.get('floor')} | {d['addr']}")
newmain.sort(key=lambda x: (x['band'], x['price']))
json.dump(newmain, open(B + '/main.json', 'w'), ensure_ascii=False)
json.dump(excl, open(B + '/excluded.json', 'w'), ensure_ascii=False)
print(f'複掛再併 {merged} 件 | 主清單 {len(newmain)} | 排除 {len(excl)}')
