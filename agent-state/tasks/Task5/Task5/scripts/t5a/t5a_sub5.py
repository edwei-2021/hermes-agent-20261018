# final4 → audit4 子集（room≥2／開放式／1房但文案疑似多房）
import json, os, re
B = os.path.expanduser('~/Task5/data/t5a')
f = json.load(open(B + '/final5.json'))
CN = {'一': 1, '二': 2, '兩': 2, '三': 3, '四': 4, '五': 5, '單': 1}
def rooms(s):
    m = re.match(r'\s*([0-9一二兩三四五單])房', str(s or ''))
    if m:
        g = m.group(1)
        return int(g) if g.isdigit() else CN.get(g, 0)
    return None
aud = set()
import os
p2 = B + '/smallaudit2.jsonl'
if os.path.exists(p2):
    for ln in open(p2, encoding='utf-8'):
        try:
            r = json.loads(ln)
            if r.get('ok'): aud.add(r['id'])
        except Exception: pass
sub, n1sus = [], 0
f = [x for x in f if x['id'] not in aud]
print('v7 新增待覆核（已有BFF覆核快取沿用）:', len(f))
for x in f:
    r = rooms(x.get('room'))
    txt = (x.get('obj_name') or '') + (x.get('extra_pk') or '')
    if r is None or r >= 2 or re.search(r'2房|兩房|二房|多房|隔間', txt):
        sub.append(x)
    elif r == 1 and re.search(r'2房|兩房|隔間', txt):
        sub.append(x)
        n1sus += 1
json.dump(sub, open(B + '/audit5.json', 'w'), ensure_ascii=False)
print('final4', len(f), '→ audit4', len(sub), '疑似多房1房件:', n1sus)
