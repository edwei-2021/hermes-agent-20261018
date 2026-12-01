# 任務5A v6 小面積電梯章節：從既有全市池預篩（權狀<18 電梯華廈/大樓/電梯公寓）
import json, os
OUT = os.path.expanduser('~/Task5/data/t5a')
rows = []
for fn in ('台北市.jsonl', '台北市_v2.jsonl'):
    p = f'{OUT}/{fn}'
    if os.path.exists(p):
        for ln in open(p, encoding='utf-8'):
            try: rows.append(json.loads(ln))
            except Exception: pass
seen = set(); cand = []
ZH = {'中山區', '松山區', '大安區', '中正區', '信義區', '大同區'}
for r in rows:
    hid = r.get('houseid')
    if not hid or hid in seen: continue
    seen.add(hid)
    if r.get('type') != '2' or r.get('is_newhouse'): continue
    if r.get('shape_name') not in ('華廈', '電梯大樓', '公寓'): continue
    if (r.get('section_name') or '') not in ZH: continue
    if not (0 < (r.get('price') or 0) <= 3000): continue
    if not (0 < (r.get('area') or 99) <= 22): continue
    cand.append({'id': hid, 'price': r.get('price'), 'shape': r.get('shape_name'),
                 'sec': r.get('section_name'), 'area': r.get('area'),
                 'room': r.get('room'), 'addr': (r.get('address') or r.get('street_name') or ''),
                 'name': r.get('community_name') or '', 'age': r.get('houseage')})
# 已處理過的公寓 id（主清/查證/排除）跳過——那些已證實無電梯
for fn in ('main.json', 'verify.json', 'excluded.json'):
    try:
        for x in json.load(open(f'{OUT}/{fn}')):
            iid = x.get('id')
            cand = [c for c in cand if c['id'] != iid]
    except Exception: pass
json.dump(cand, open(OUT + '/cand4.json', 'w'), ensure_ascii=False, indent=1)
print('cand4:', len(cand))
import collections
print(collections.Counter(c['shape'] for c in cand))
