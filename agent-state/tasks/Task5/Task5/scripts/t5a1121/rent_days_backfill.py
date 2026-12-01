# 租金刊登天數回填：舊快照 age_days＋快照間隔 8 天（11-13→11-21），僅補池未標記者
import json
D = '/home/kevin/Task5/data/t5a1121/'
old = json.load(open('/home/kevin/Task5/data/t5a/rents_live.json', encoding='utf-8'))
omap = {}
for v in old.values():
    for it in (v.get('items') or []):
        if it.get('age_days') is not None:
            omap[str(it.get('id'))] = it['age_days']
rl = json.load(open(D + 'rents_live.json', encoding='utf-8'))
filled = 0
for v in rl.values():
    for it in (v.get('items') or []):
        if it.get('age_days') is None and str(it.get('id')) in omap:
            it['age_days'] = omap[str(it['id'])] + 8
            filled += 1
json.dump(rl, open(D + 'rents_live.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('backfilled', filled)
