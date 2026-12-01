# 任務5A v7 電梯章節（Ed 更正口徑）：權狀 >15 坪、電梯華廈/電梯大樓/電梯公寓、總價 ≤3000 萬、六行政區
import json, os, collections
OUT = os.path.expanduser('~/Task5/data/t5a')
rows = []
for fn in ('台北市_1113.jsonl', '台北市.jsonl', '台北市_v2.jsonl'):  # 1113 快照優先（同 id 取新價）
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
    if not ((r.get('area') or 0) > 15): continue
    cand.append({'id': hid, 'price': r.get('price'), 'shape': r.get('shape_name'),
                 'sec': r.get('section_name'), 'area': r.get('area'),
                 'room': r.get('room'), 'addr': (r.get('address') or r.get('street_name') or ''),
                 'name': r.get('community_name') or '', 'age': r.get('houseage')})
for fn in ('main.json', 'verify.json', 'excluded.json'):
    try:
        ids = {x.get('id') for x in json.load(open(f'{OUT}/{fn}'))}
        cand = [c for c in cand if c['id'] not in ids]
    except Exception: pass
json.dump(cand, open(OUT + '/cand5.json', 'w'), ensure_ascii=False, indent=1)
print('cand5:', len(cand))
print(collections.Counter(c['shape'] for c in cand))
have = set()
for i in (0, 1, 2):
    p = f'{OUT}/det_4_{i}.jsonl'
    if os.path.exists(p):
        for ln in open(p, encoding='utf-8'):
            try: have.add(json.loads(ln)['id'])
            except Exception: pass
new = [c for c in cand if c['id'] not in have]
print('已有詳情:', len(cand) - len(new), '| 需新抓:', len(new))
json.dump(new, open(OUT + '/new5.json', 'w'), ensure_ascii=False)
