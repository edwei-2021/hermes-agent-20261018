# 11-21 實價橋接：舊正典口徑（t5a_cases5.py 原樣：get_comparable_transactions・radius_m 2000・years 3・limit 20・同建物形態）
# 沿用 11-13 已抓 cases.json（2km 口徑）為快取，只補抓本報告缺件；med_up/ratio 一律以本輪 item 現價重算。
import json, os, re, subprocess, time

D0 = os.path.expanduser('~/Task5/data/t5a')
D2 = os.path.expanduser('~/Task5/data/t5a1121')
MCP = 'https://toestate.tw/mcp'
cases = json.load(open(D0 + '/cases.json', encoding='utf-8'))
targets = []
for f in ('main.json', 'sel5.json', 'verify.json'):
    targets += json.load(open(D2 + '/' + f, encoding='utf-8'))
auc = json.load(open(D2 + '/auc_ch.json', encoding='utf-8'))
FINAL = {str(x['id']): x for x in targets}
for cid in auc:
    if cid not in FINAL:
        j = D0 + '/final.json'
        for x in json.load(open(j, encoding='utf-8')):
            FINAL.setdefault(str(x['id']), x)


def call(args, tag):
    payload = json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call',
                          'params': {'name': 'get_comparable_transactions', 'arguments': args}}, ensure_ascii=False)
    out = f'{D2}/_tmpc_{tag}.json'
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
okc = need = empty = 0
for i, x in enumerate(targets, 1):
    cid = str(x['id'])
    if cases.get(cid) and cases[cid].get('comps'):
        okc += 1
        continue
    ll = x.get('latlng')
    if not ll:
        need += 1
        continue
    lat, lng = ll
    fl = num(re.match(r'\s*(\d+)', x.get('floor') or '').group(1)) if re.match(r'\s*(\d+)', x.get('floor') or '') else None
    age = num(x.get('age'))
    btype = BT.get(x.get('shape') or '', '公寓')
    j = call({'lat': lat, 'lng': lng, 'area_ping': x['qz'], 'floor': fl, 'age_years': age,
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
        cases[cid] = {'comps': comps, 'n': len(comps)}
        okc += 1
    else:
        cases[cid] = {'comps': [], 'n': 0}
        empty += 1
    if i % 20 == 0:
        json.dump(cases, open(D2 + '/cases.json', 'w', encoding='utf-8'), ensure_ascii=False)
        print(f'CASES {i}/{len(targets)} ok={okc} empty={empty} nopin={need}', flush=True)
    time.sleep(0.6)

# 中位數與掛牌比：以本輪現價全面重算（沿用件也更新）
for x in targets:
    cid = str(x['id'])
    cs = cases.get(cid)
    if cs and cs.get('comps'):
        ups = sorted(c['up'] for c in cs['comps'])
        med = ups[len(ups) // 2] if ups else None
        cs['med_up'] = med
        cs['ratio'] = round(x['price'] / (med * x['qz']), 2) if med else None
json.dump(cases, open(D2 + '/cases.json', 'w', encoding='utf-8'), ensure_ascii=False)
hit = sum(1 for x in targets if (cases.get(str(x['id'])) or {}).get('comps'))
print(f'CASES1121_DONE targets={len(targets)} comps_hit={hit} fetched_empty={empty} nopin={need}')
