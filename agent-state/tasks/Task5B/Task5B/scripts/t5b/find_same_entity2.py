# 除錯同實體查找：pool 欄位格式＋改以路段關鍵字重搜
import json, os, re

B = os.path.expanduser('~/Task5B/data/t5b')
pool = [json.loads(l) for l in open(B + '/台北市_5B.jsonl', encoding='utf-8') if l.strip()]
print('sample keys:', list(pool[0].keys()))
print('sample:', json.dumps({k: pool[0].get(k) for k in ('houseid', 'region_name', 'section_name', 'street_name', 'address', 'price', 'area', 'floor', 'shape_name')}, ensure_ascii=False))

def blob(p):
    return ' '.join(str(p.get(k) or '') for k in ('region_name', 'section_name', 'street_name', 'address', 'title', 'community_name'))

for road, qz, floor, pid in (('泰順街', 43.83, '5F', '20935964'),
                             ('樂業街', 22.15, '4F', '20817228'),
                             ('敦化南路二段200巷', 27.59, '5F', '20936483')):
    print(f'\n=== {road} (target {pid}) ===')
    n = 0
    for p in pool:
        if road not in blob(p):
            continue
        n += 1
        ap = float(p.get('area') or 0)
        fl = str(p.get('floor') or '')
        mark = '★' if (abs(ap - qz) <= 0.8 and fl.startswith(floor)) else ' '
        print(f"{mark} id={p.get('houseid')} 價={p.get('price')} 使用坪={ap} 樓={fl} 型={p.get('shape_name')} 標={(p.get('title') or '')[:32]!r} 址={blob(p)[:46]}")
    print(f'({road}: {n} 筆列於掃描池)')
