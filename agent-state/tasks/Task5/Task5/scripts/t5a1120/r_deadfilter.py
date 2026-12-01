# 電梯章死件剔除：sel5.json 依覆核死名單過濾（覆核確認下架＝號碼作廢）
import json, os
B = os.path.expanduser('~/Task5/data/t5a1120')
dead = {str(e['id']) for e in json.load(open(B + '/gone_in_report_1120.json'))} if os.path.exists(B + '/gone_in_report_1120.json') else set()
if not dead:
    print('DEADFILTER_DONE dead=0')
    raise SystemExit
sel = json.load(open(B + '/sel5.json'))
kept = [x for x in sel if str(x['id']) not in dead]
dropped = [x for x in sel if str(x['id']) in dead]
json.dump(kept, open(B + '/sel5.json', 'w'), ensure_ascii=False)
print(f'DEADFILTER_DONE sel5 {len(sel)}→{len(kept)} 剔 {len(dropped)}')
