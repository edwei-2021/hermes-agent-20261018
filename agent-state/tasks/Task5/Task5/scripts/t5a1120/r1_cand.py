# v3 候選：舊池∪新池 聯集（offset 掃描有漂移漏抓，單次掃描缺席≠下架）
import json, os
from collections import Counter
OUT = os.path.expanduser('~/Task5/data/t5a1120')
rows, seen = [], set()
audit = Counter()
for f in ('台北市_1120.jsonl', '台北市_1113.jsonl'):
    p = f'{OUT}/{f}'
    if not os.path.exists(p):
        continue
    for ln in open(p, encoding='utf-8'):
        try:
            t = json.loads(ln)
        except Exception:
            continue
        hid = t['houseid']
        if hid in seen:
            continue
        seen.add(hid)
        audit['總件數'] += 1
        if t.get('type') != '2':
            audit['非住宅'] += 1
            continue
        if t.get('is_newhouse'):
            audit['新建案'] += 1
            continue
        try:
            pr = float(t.get('price') or 0)
        except Exception:
            pr = 0
        if not (0 < pr <= 3000):
            audit['總價>3000萬或0'] += 1
            continue
        rows.append({'id': hid, 'price': pr, 'unit_list': t.get('unitprice'),
                     'district': t.get('section_name'), 'address': t.get('address') or t.get('street_name') or '',
                     'name': t.get('community_name') or t.get('title') or '', 'floor': t.get('floor') or '',
                     'tag': t.get('tag') or [], 'area_list': t.get('area')})
json.dump(rows, open(f'{OUT}/cand.json', 'w'), ensure_ascii=False)
json.dump(dict(audit), open(f'{OUT}/audit_cand_v3.json', 'w'), ensure_ascii=False)
print('聯集池', audit['總件數'], '→ 候選', len(rows))
print('排除:', dict(audit))
