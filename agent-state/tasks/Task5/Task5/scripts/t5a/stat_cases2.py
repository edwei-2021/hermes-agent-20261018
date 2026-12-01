# 達標統計：174 目標中 comps≥3 與 rent items≥3 比率；列出未達標件
import json
B = '/home/kevin/Task5/data/t5a'
t = set(map(str, json.load(open(B + '/cases_targets.json'))))
cases = json.load(open(B + '/cases.json'))
rents = json.load(open(B + '/rents.json'))
c3 = [i for i in t if len((cases.get(i) or {}).get('comps') or []) >= 3]
c12 = [i for i in t if 0 < len((cases.get(i) or {}).get('comps') or []) < 3]
c0 = [i for i in t if not (cases.get(i) or {}).get('comps')]
r3 = [i for i in t if len((rents.get(i) or {}).get('items') or []) >= 3]
r0 = [i for i in t if not (rents.get(i) or {}).get('items')]
print(f'實價 ≥3筆: {len(c3)}/{len(t)} | 1-2筆: {len(c12)} | 0筆: {len(c0)}')
print('實價未達標:', c12 + c0)
print(f'租賃 ≥3筆: {len(r3)}/{len(t)} | 不足: {sorted(r0)}')
