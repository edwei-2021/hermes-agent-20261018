# Ed 11-10：每件標的都要 ≥3 筆附近2公里相似實價登錄 ＋ ≥3 筆相似租金（不是只有每帶前30）
# 改 t5a_cases.py：全量 cases_targets；實價取 comparable 前3、不足放寬半徑重試；租金取 comps 前3。
import json, os, re, subprocess, time
B = os.path.expanduser('~/Task5/data/t5a')
MCP = 'https://toestate.tw/mcp'
FINAL = {str(x['id']): x for x in json.load(open(B + '/final.json'))}
targets = json.load(open(B + '/cases_targets.json'))
CASES = B + '/cases.json'
RENTS = B + '/rents.json'
cases = json.load(open(CASES)) if os.path.exists(CASES) else {}
rents = json.load(open(RENTS)) if os.path.exists(RENTS) else {}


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


def fmt_comp(c):
    return {'date': c.get('date'), 'addr': c.get('address'),
            'w': round((c.get('total_price') or 0) / 10000),
            'up': round((c.get('unit_price_ping') or 0) / 10000, 1),
            'qz': c.get('area_ping'), 'floor': f"{c.get('floor')}/{c.get('floor_total')}",
            'age': round(c.get('age_years') or 0), 'dist': round(c.get('distance_m') or 0),
            'type': c.get('building_type')}


def fmt_rent(c):
    return {'date': c.get('transaction_date'), 'addr': c.get('address_norm'),
            'rent': c.get('rent'), 'qz': c.get('area_ping'),
            'layout': f"{c.get('rooms')}房{c.get('halls')}廳", 'floor': f"{c.get('floor_num')}/{c.get('floor_total')}",
            'type': c.get('building_type'), 'dist': round(c.get('dist_m') or 0)}


okc = okr = 0
for i, cid in enumerate(targets, 1):
    x = FINAL.get(cid)
    if not x or not x.get('latlng'):
        continue
    lat, lng = x['latlng']
    fl = num(re.match(r'\s*(\d+)', x.get('floor') or '').group(1)) if re.match(r'\s*(\d+)', x.get('floor') or '') else None
    age = num(x.get('age'))
    qz = x.get('qz')
    # 實價：2km 起，<3 筆依序放寬 3000/4000
    if cid not in cases or len(cases[cid].get('comps', [])) < 3:
        comps = []
        for rad in (2000, 3000, 4000):
            j = call('get_comparable_transactions',
                     {'lat': lat, 'lng': lng, 'area_ping': qz, 'floor': fl, 'age_years': age,
                      'building_type': '公寓', 'radius_m': rad, 'years': 3, 'limit': 20}, 'c')
            if j and j.get('comparables'):
                comps = [fmt_comp(c) for c in j['comparables']]
                if len(comps) >= 3:
                    break
        if comps:
            ups = sorted(c['up'] for c in comps[:10] if c.get('up'))
            med = ups[len(ups) // 2] if ups else None
            cases[cid] = {'comps': comps[:3], 'n_all': len(comps), 'med_up': med,
                          'ratio': round(x['price'] / (med * qz), 2) if med and qz else None}
            okc += 1
        else:
            cases.setdefault(cid, {'comps': [], 'n_all': 0})
        json.dump(cases, open(CASES, 'w'), ensure_ascii=False)
        time.sleep(0.6)
    # 租金：整層住家 comps 前3
    if cid not in rents or len(rents[cid].get('items', [])) < 3:
        rt = '整層住家'
        j = call('check_rent', {'address': f"台北市{x['addr']}", 'county': '台北市',
                                'town': x['district'], 'rent_type': rt, 'area_ping': qz}, 'r')
        items_r = []
        st = None
        if j:
            if j.get('comps'):
                items_r = [fmt_rent(c) for c in j['comps'][:3]]
            if (j.get('stats') or {}).get('n'):
                s = j['stats']; t = j.get('town') or {}
                st = {'n': s.get('n'), 'median': s.get('median'), 'p25': s.get('p25'),
                      'p75': s.get('p75'), 'radius': s.get('radius_m'),
                      'group': (j.get('subject') or {}).get('group_label'), 'town_median': t.get('median_1y')}
        if items_r or st:
            rents[cid] = {'items': items_r, 'stats': st}
            okr += 1
        else:
            rents.setdefault(cid, {'items': [], 'stats': None})
        json.dump(rents, open(RENTS, 'w'), ensure_ascii=False)
        time.sleep(0.6)
    if i % 15 == 0:
        print(f'{i}/{len(targets)} 實價 ok {okc} 租 ok {okr}', flush=True)
print(f'ALL 實價 {sum(1 for v in cases.values() if v.get("comps"))}/{len(targets)} '
      f'租金 {sum(1 for v in rents.values() if v.get("items"))}/{len(targets)}', flush=True)
