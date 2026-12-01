# 5A-3 1116：補cases（同型附近實價）給缺的 A/B 候選；ToEstate MCP，增量
import json, os, re, subprocess, time
B = os.path.expanduser('~/Task5/data/t5a')
MCP = 'https://toestate.tw/mcp'
MAIN = {str(x['id']): x for x in json.load(open(B + '/main.json'))}
SE4 = {str(x['id']): x for x in json.load(open(B + '/sel5.json'))}
cases = json.load(open(B + '/cases.json'))
sel = json.load(open(B + '/t5a3_sel1116.json'))
def uy(x):
    u = x.get('unit') or 0
    return u * 10000 if u and u < 30000 else u
targets = []
for i in sel['A']:
    if i not in cases:
        targets.append(('A', i))
for i in sel['Bcand']:
    if i not in cases:
        targets.append(('B', i))
print('targets', targets, flush=True)

def call(name, args, tag):
    payload = json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call',
                          'params': {'name': name, 'arguments': args}}, ensure_ascii=False)
    out = f'{B}/_tmp_{tag}.json'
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

for g, cid in targets:
    x = MAIN.get(cid) or SE4.get(cid)
    if not x or not x.get('latlng'):
        continue
    lat, lng = x['latlng']
    flm = re.match(r'\s*(\d+)', x.get('floor') or '')
    fl = int(flm.group(1)) if flm else None
    age = num(x.get('age'))
    btype = '公寓' if g == 'A' else '電梯大樓'
    price = x.get('price') or 0
    j = call('get_comparable_transactions',
             {'lat': lat, 'lng': lng, 'area_ping': x['qz'], 'floor': fl, 'age_years': age,
              'building_type': btype, 'radius_m': 2000, 'years': 3, 'limit': 20}, 'cf')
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
                      'ratio': round(price / (med * x['qz']), 2) if med else None}
        print(f'{g} {cid} comps={len(comps)} med={med}', flush=True)
    else:
        cases[cid] = {'comps': [], 'n': 0}
        print(f'{g} {cid} comps=0', flush=True)
    json.dump(cases, open(B + '/cases.json', 'w'), ensure_ascii=False)
    time.sleep(0.6)
print('CASESFIX_DONE', flush=True)
