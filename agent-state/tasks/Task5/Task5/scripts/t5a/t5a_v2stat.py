# v2 對帳：新 baseline 中新增件（未進過 cases）清單；未登持分新件 → SERP 佇列
import json
B = '/home/kevin/Task5/data/t5a'
main = json.load(open(B + '/main.json'))
ver = json.load(open(B + '/verify.json'))
ex = json.load(open(B + '/excluded.json'))
cases = json.load(open(B + '/cases.json'))
rents = json.load(open(B + '/rents.json'))
known = set(cases) | set(rents)
tgt = json.load(open(B + '/cases_targets.json'))
if isinstance(tgt, dict):
    tgt = tgt.get('ids', tgt)
new_ids = [str(t) if not isinstance(t, dict) else str(t.get('id')) for t in tgt]
new_ids = [i for i in new_ids if i not in known]
print(f'目標 {len(tgt)} | 已有對照 {len(tgt) - len(new_ids)} | 新件 {len(new_ids)}')
byid = {str(x['id']): x for x in main + ver}
small = sum(1 for x in main if x.get('small'))
print(f'主清單 {len(main)}（小公寓 {small}）| 查證 {len(ver)} | 附錄 {len(ex)}')
# 新件中未登持分 → SERP
noland = [i for i in new_ids if i in byid and not byid[i].get('td')]
print('新件未登持分（需SERP）:', noland)
for i in noland:
    x = byid[i]
    print(' ', i, x.get('addr') or x.get('name'), x.get('price'))
json.dump({'new_ids': new_ids, 'noland': noland}, open(B + '/v2_new.json', 'w'))
# 下架 26 件是否已確認不在主清單
gone = set(map(str, json.load(open(B + '/pool_diff.json'))['gone']))
leak = [x['id'] for x in main + ver if str(x['id']) in gone]
print('下架殘留:', leak)
