# 任務5B 步驟2：候選過濾（第三區域只涉中正／大安；零面積預篩，權狀篩選留到 sel 用詳情值）
import json, os, collections
OUT = os.path.expanduser('~/Task5B/data/t5b')
rows = []
for ln in open(OUT + '/台北市_5B.jsonl', encoding='utf-8'):
    try: rows.append(json.loads(ln))
    except Exception: pass
seen = set(); cand = []
ZH = {'中正區', '大安區'}
for r in rows:
    hid = r.get('houseid')
    if not hid or hid in seen: continue
    seen.add(hid)
    if r.get('type') != '2' or r.get('is_newhouse'): continue
    if r.get('shape_name') not in ('華廈', '電梯大樓', '公寓'): continue
    if (r.get('section_name') or '') not in ZH: continue
    if not (0 < (r.get('price') or 0) <= 3500): continue
    cand.append({'id': hid, 'price': r.get('price'), 'shape': r.get('shape_name'),
                 'sec': r.get('section_name'), 'area': r.get('area'),
                 'room': r.get('room'), 'addr': (r.get('address') or r.get('street_name') or ''),
                 'name': r.get('community_name') or '', 'age': r.get('houseage'),
                 'title': r.get('title') or ''})
json.dump(cand, open(OUT + '/cand5b.json', 'w'), ensure_ascii=False, indent=1)
print('cand5b:', len(cand))
print(collections.Counter(c['shape'] for c in cand))
print(collections.Counter(c['sec'] for c in cand))
