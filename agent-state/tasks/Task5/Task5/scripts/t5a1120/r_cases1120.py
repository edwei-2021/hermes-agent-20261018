# 實價核對補抓 v2（toestate MCP 11-21 改版：get_comparable_transactions，80m 圈＋同建物形態＋面積±30% 後篩）
# schema 沿用旧版：cases[cid] = {'ref': 參考均價萬/坪(同型≤3000萬且15萬~115萬, ≥2筆), 'w': 形態筆數, 'n', 'rows'}
import json, os, re, time, subprocess
B = os.path.expanduser('~/Task5/data/t5a1120')
cases = json.load(open(B + '/cases.json', encoding='utf-8'))
TARGETS = []
for f in ('main.json', 'sel5.json', 'verify.json', 'prev_main.json', 'prev_sel5.json', 'prev_verify.json'):
    p = B + '/' + f
    if os.path.exists(p):
        for x in json.load(open(p, encoding='utf-8')):
            TARGETS.append((str(x['id']), x))
for f in ('sinyi_targets.json', 'sinyi_items.json'):
    p = B + '/' + f
    if os.path.exists(p):
        try:
            for x in json.load(open(p, encoding='utf-8')):
                if isinstance(x, dict) and x.get('latlng'):
                    TARGETS.append((str(x['id']), x))
        except Exception:
            pass

def flt(x):
    t = re.sub(r'[^\d/.]', '', str(x.get('floor') or ''))
    if '/' in t:
        a, b = t.split('/', 1)
        if a.isdigit() and b.isdigit() and int(b) > 0:
            f_, F = int(a), int(b)
            return (max(f_, 1), F)
    return None

def bt(x):
    if x.get('btype'):
        return x['btype']
    sh = str(x.get('shape') or x.get('purpose') or '')
    if '公寓' in sh:
        return '公寓'
    if '華廈' in sh:
        return '華廈'
    if '電梯' in sh or '大樓' in sh:
        return '電梯大廈'
    return '公寓' if not x.get('lift') else '電梯大廈'

TYPE_OK = {'公寓': {'公寓'}, '華廈': {'華廈', '住宅大樓'}, '電梯大廈': {'住宅大樓', '電梯大廈', '華廈', '商業大樓'}}

def call(tool, args):
    payload = json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call',
                          'params': {'name': tool, 'arguments': args}})
    for a in range(3):
        try:
            r = subprocess.run(['curl', '-s', '--max-time', '60', '-X', 'POST', 'https://toestate.tw/mcp',
                                '-H', 'Content-Type: application/json',
                                '-H', 'Accept: application/json, text/event-stream',
                                '-d', payload], capture_output=True, text=True, timeout=70)
            m = re.search(r'data: (\{.*\})', r.stdout, re.S)
            raw = m.group(1) if m else r.stdout
            j = json.loads(raw)
            if j.get('result', {}).get('isError'):
                return None
            return json.loads(j['result']['content'][0]['text'])
        except Exception:
            time.sleep(2 + a * 3)
    return None

todo = [(cid, x) for cid, x in TARGETS
        if not cases.get(cid, {}).get('rows') and x.get('latlng')]
print('todo', len(todo), flush=True)
n_ok = n_miss = 0
for cid, x in todo:
    la, ln = x['latlng'][0], x['latlng'][1]
    btv = bt(x)
    args = {'lat': la, 'lng': ln, 'years': 3}
    county = str(x.get('addr') or '')[:3]
    if county:
        args['county'] = county
    if x.get('qz'):
        args['area_ping'] = round(x['qz'], 1)
    fl = flt(x)
    if fl:
        args['floor'] = fl[0]
    j = call('get_comparable_transactions', args)
    rows = []
    wu = cnt = 0
    if j and isinstance(j.get('comparables'), list):
        want = TYPE_OK.get(btv, set())
        qz = x.get('qz') or 0
        for c in j['comparables']:
            try:
                if c.get('distance_m') is not None and float(c['distance_m']) > 80:
                    continue
                if want and str(c.get('building_type') or '') not in want:
                    continue
                area = float(c['area_ping'])
                if qz and abs(area - qz) / qz > 0.3:
                    continue
                if c.get('parking_priced'):
                    continue
                price = float(c['total_price'])
                up = int(round(float(c.get('unit_price_ping') or price / area)))
                rows.append({'d': c['date'], 'seg': c['address'], 'a': round(area, 1),
                             'p': int(round(price / 10000)), 'u': up, 'f': c.get('floor')})
                if price <= 30000000 and 150000 <= up <= 1150000:
                    wu += up
                    cnt += 1
            except Exception:
                pass
    rows = sorted(rows, key=lambda r: r['d'], reverse=True)[:6]
    cases[cid] = {'ref': (round(wu / cnt / 10000, 1) if cnt >= 2 else None),
                  'w': (str(btv) + ('≤3樓' if (flt(x) or (9, 9))[0] <= 3 and '公寓' in str(btv) else '') + f'{cnt}筆'),
                  'n': cnt, 'rows': rows}
    if rows:
        n_ok += 1
    else:
        n_miss += 1
    if (n_ok + n_miss) % 10 == 0:
        json.dump(cases, open(B + '/cases.json', 'w'), ensure_ascii=False)
        print(f'CASES {n_ok + n_miss}/{len(todo)} 有件={n_ok} 空={n_miss}', flush=True)
    time.sleep(0.4)
json.dump(cases, open(B + '/cases.json', 'w'), ensure_ascii=False)
print(f'CASES_DONE ok={n_ok} miss={n_miss}', flush=True)
