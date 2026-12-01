# 前版（11-13/11-16 正式版）章節成員快照 → prev_ids.json（供【新增】標註與下架附錄基準）
import json, os
OLD = os.path.expanduser('~/Task5/data/t5a')
B = os.path.expanduser('~/Task5/data/t5a1120')
main = json.load(open(OLD + '/main.json', encoding='utf-8'))
sel5 = json.load(open(OLD + '/sel5.json', encoding='utf-8'))
ver = json.load(open(OLD + '/verify.json', encoding='utf-8'))
NORMAL = [x for x in main if not x.get('small')]
ids = {
    'NORMAL': [str(x['id']) for x in NORMAL],
    'SPECIAL': [str(x['id']) for x in main if x.get('special')],
    'B': [str(x['id']) for x in sel5],
    'VERIFY': [str(x['id']) for x in ver],
}
ids['ALL'] = sorted(set(ids['NORMAL'] + ids['SPECIAL'] + ids['B'] + ids['VERIFY']))
json.dump(ids, open(B + '/prev_ids.json', 'w'), ensure_ascii=False)
json.dump(main, open(B + '/prev_main.json', 'w'), ensure_ascii=False)
json.dump(sel5, open(B + '/prev_sel5.json', 'w'), ensure_ascii=False)
json.dump(ver, open(B + '/prev_verify.json', 'w'), ensure_ascii=False)
print('PREV_IDS', {k: len(v) for k, v in ids.items()})
