# 任務5A v6：小面積電梯章節——附近實價（電梯型 building_type）＋租賃，寫入 cases.json/rents.json（增量）
import json, os, re, subprocess, time
B = os.path.expanduser('~/Task5/data/t5a')
MCP = 'https://toestate.tw/mcp'
items = [x for x in json.load(open(B + '/sel4.json')) if x.get('band_rank', 999) <= 30]
CASES = B + '/cases.json'
RENTS = B + '/rents.json'
cases = json.load(open(CASES)) if os.path.exists(CASES) else {}
rents = json.load(open(RENTS)) if os.path.exists(RENTS) else {}

def call(name, args, tag):
    payload = json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call',
                          'params': {'name': name, 'arguments': args}}, ensure_ascii=False)
    out = f'{B}/_tmp4_{tag}.json'
    for attempt in range(3):
        try:
            subprocess.run(['curl', '-sS', '-H', 'Content-Type: application/json',
                            '-H', 'Accept: application/json, text/event-stream',
                            '--data-binary', '@-', MCP, '-o', out],
                           input=payload.encode(), timeout=90, capture_output=True)
            for ln in open(out, encoding='utf-8'):
                if ln.startswith('data:'):
                    d = json.loads(ln[5:])
                    if 'error' in d:
                        return None
                    return json.loads(d['result']['content'][0]['text'])
        except Exception:
            pass
        time.sleep(2 + attempt * 2)
    return None

def num(s, dflt=None):
    m = re.search(r'[\d.]+', str(s or ''))
    return float(m.group()) if m else dflt

BT = {'電梯大樓': '大樓', '大樓': '大樓', '華廈': '華廈'}
okc = okr = failc = failr = 0
for i, x in enumerate(items, 1):
    cid = str(x['id'])
    lat, lng = x['latlng']
    fl = num(re.match(r'\s*(\d+)', x.get('floor') or '').group(1)) if re.match(r'\s*(\d+)', x.get('floor') or '') else None
    age = num(x.get('age'))
    btype = BT.get(x.get('shape') or '', '公寓')
    if cid not in cases:
        j = call('get_comparable_transactions',
                 {'lat': lat, 'lng': lng, 'area_ping': x['qz'], 'floor': fl, 'age_years': age,
                  'building_type': btype, 'radius_m': 2000, 'years': 3, 'limit': 20}, 'c')
        if j and j.get('comparables'):
            comps = []
            for c in j['comparables']:
                comps.append({'date': c.get('date'), 'addr': c.get('address'),
                              'w': round((c.get('total_price') or 0) / 10000),
                              'up': round((c.get('unit_price_ping') or 0) / 10000, 1),
                              'qz': c.get('area_ping'), 'floor': f"{c.get('floor')}/{c.get('floor_total')}",
                              'age': round(c.get('age_years') or 0), 'dist': round(c.get('distance_m') or 0),
                              'type': c.get('building_type')})
            ups = sorted(c['up'] for c in comps)
            med = ups[len(ups) // 2] if ups else None
            cases[cid] = {'comps': comps, 'n': len(comps), 'med_up': med,
                          'ratio': round(x['price'] / (med * x['qz']), 2) if med else None}
            okc += 1
        else:
            cases[cid] = {'comps': [], 'n': 0}
            failc += 1
        json.dump(cases, open(CASES, 'w'), ensure_ascii=False)
        time.sleep(0.6)
    if cid not in rents:
        j = call('check_rent',
                 {'address': x['addr'], 'county': '台北市', 'town': x['district'],
                  'rent_type': '整層住家', 'area_ping': x['qz']}, 'r')
        if j and (j.get('stats') or {}).get('n'):
            s = j['stats']; t = j.get('town') or {}
            rents[cid] = {'n': s.get('n'), 'median': s.get('median'), 'p25': s.get('p25'),
                          'p75': s.get('p75'), 'radius': s.get('radius_m'), 'group': j.get('subject', {}).get('group_label'),
                          'town_median': t.get('median_1y'), 'located': j.get('subject', {}).get('located')}
            okr += 1
        else:
            rents[cid] = {'n': 0}
            failr += 1
        json.dump(rents, open(RENTS, 'w'), ensure_ascii=False)
        time.sleep(0.6)
    if i % 10 == 0:
        print(f'{i}/{len(items)} comp ok/fail {okc}/{failc} rent ok/fail {okr}/{failr}', flush=True)
print(f'ALL4 實價 {len(cases)} 件（本轮ok {okc} fail {failc}）租赁 {len(rents)} 件（ok {okr} fail {failr}）', flush=True)
