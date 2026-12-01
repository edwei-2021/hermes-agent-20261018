# 地圖資料：main/sel5/sinyi → map5a3_1120.json（t5a3_map 格式）
import json, os, csv
B = os.path.expanduser('~/Task5/data/t5a1120')
pub = {}
for ln in open(B + '/pubfac_dom.jsonl', encoding='utf-8'):
    try:
        r = json.loads(ln)
        if r.get('ratio') is not None:
            pub[str(r['id'])] = r['ratio']
    except Exception:
        pass
mrt = list(csv.DictReader(open(os.path.expanduser('~/CommonTasks/mrt/mrt_stations.csv'))))
def near_mrt(la, ln):
    best, bd = '', 9e9
    for s in mrt:
        try:
            d2 = ((la - float(s['latitude'])) * 111000) ** 2 + ((ln - float(s['longitude'])) * 100600) ** 2
        except Exception:
            continue
        if d2 < bd:
            bd, best = d2, s.get('name') or s.get('station') or ''
        if bd ** 0.5 < 400:
            break
    return best, int(bd ** 0.5)
rows = []
for fn, grp in (('main.json', 'A'), ('sel5.json', 'B'), ('sinyi_items.json', 'S')):
    p = B + '/' + fn
    if not os.path.exists(p):
        continue
    for x in json.load(open(p, encoding='utf-8')):
        t = x.get('latlng')
        if isinstance(t, str):
            t = json.loads(t)
        if not t:
            continue
        m, mm = near_mrt(t[0], t[1])
        rows.append({'id': str(x['id']), 'grp': grp, 't': (x.get('title') or x.get('name') or '')[:30],
                     'addr': x.get('addr') or x.get('address') or '', 'price': x.get('price'),
                     'unit': x.get('unit'), 'qz': x.get('qz'), 'floor': x.get('floor'),
                     'age': x.get('age'), 'ratio': pub.get(str(x['id'])),
                     'mrt': m, 'mrt_m': mm, 'lat': t[0], 'lng': t[1], 'url': x.get('url', '')})
json.dump(rows, open(B + '/map5a3_1120.json', 'w'), ensure_ascii=False)
print('MAPROWS', len(rows))
