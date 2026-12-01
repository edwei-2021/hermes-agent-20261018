# 5A 租金參考 v3：Ed 11-16 指定「租金請改用分租套房提供，不是整間」
# 正典來源＝591租屋網目前刊登中【分租套房】（kind 取自 rent_kind.jsonl 重抓類別）
# 3km 內最近 3 筆；不足依序以獨立套房、雅房補列（標註類別）；參考租金帶＝800m 內分租套房月租中位
# 輸出 rents_live.json {目標id: {items:[...], stats:{...}}}
import json, os, math
B = os.path.expanduser('~/Task5/data/t5a1120')

def hav(a, b, c, d):
    return math.hypot((c - a) * 111320.0, (d - b) * 111320.0 * math.cos(math.radians(a)))

kindmap = {}
for ln in open(B + '/rent_kind.jsonl', encoding='utf-8'):
    try:
        r = json.loads(ln)
        kindmap[str(r['id'])] = r.get('kind') or ''
    except Exception:
        pass
print('kind map:', len(kindmap))

pool = []
for ln in open(B + '/rent_live_pool.jsonl', encoding='utf-8'):
    try:
        r = json.loads(ln)
        if r.get('lat') and r.get('rent') and r['rent'] > 1000:
            r['k2'] = kindmap.get(str(r['id']), '') or '未登'
            pool.append(r)
    except Exception:
        pass
import collections
print('pool live:', len(pool), collections.Counter(r['k2'] for r in pool).most_common())

def stats(vals, grp):
    v = sorted(vals)
    if not v:
        return {}
    n = len(v)
    return {'n': n, 'median': v[n // 2] if n % 2 else int((v[n // 2 - 1] + v[n // 2]) / 2),
            'p25': v[int(n * 0.25)], 'p75': v[min(n - 1, int(n * 0.75))], 'group': grp}

targets = {}
for fn in ('main.json', 'sel5.json', 'sinyi_items.json'):
    for x in json.load(open(B + '/' + fn)):
        t = x.get('latlng')
        if not t:
            continue
        targets[str(x['id'])] = {'lat': t[0], 'lng': t[1]}

out = {}
for cid, t in targets.items():
    cands = []
    for r in pool:
        d = hav(t['lat'], t['lng'], r['lat'], r['lng'])
        if d <= 3000:
            cands.append((r, d))
    tiers = {'分租套房': 0, '獨立套房': 1, '雅房': 2, '共生公寓': 2}
    sel = sorted([c for c in cands if tiers.get(c[0]['k2'], 9) < 9],
                 key=lambda c: (tiers[c[0]['k2']], c[1]))[:3]
    items = []
    for r, d in sel:
        items.append({'id': r['id'], 'rent': r['rent'], 'qz': r.get('ping'),
                      'layout': r.get('layout') or '', 'addr': (r.get('addr') or r['sec']),
                      'type': r['k2'] + (('・' + r['shape']) if r.get('shape') else ''),
                      'dist': int(round(d)), 'age_days': r.get('age_days'),
                      'url': f"https://rent.591.com.tw/{r['id']}"})
    near8 = [r['rent'] for r, d in cands if d <= 800 and r['k2'] == '分租套房']
    st = stats(near8, '分租套房')
    out[cid] = {'items': items, 'stats': st}
json.dump(out, open(B + '/rents_live.json', 'w', encoding='utf-8'), ensure_ascii=False)
withi = sum(1 for v in out.values() if v['items'])
pure = sum(1 for v in out.values() if v['items'] and all('分租套房' in it['type'] for it in v['items']))
print('targets', len(targets), 'covered', len(out), 'with_items', withi, 'pure_分租', pure)
print('dist max:', max((it['dist'] for v in out.values() for it in v['items']), default=0))
