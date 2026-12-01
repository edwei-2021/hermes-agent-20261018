# 任務6A：北市捷運站座標（OSM Overpass，路線 network 含「台北捷運」者才算；環線/機場捷運自動排除）
import requests, json, os, time, math
OUT = os.path.expanduser('~/Task6/data/6a')
os.makedirs(OUT, exist_ok=True)
Q = """
[out:json][timeout:120];
(
  node["railway"="station"](bbox:24.93,121.40,25.26,121.70);
);
rel(bn)["type"="route"];
>>;
.out body qt;
"""
j = None
for ep in ('https://overpass-api.de/api/interpreter',
           'https://z.overpass-api.de/api/interpreter',
           'https://overpass.kumi.systems/api/interpreter'):
    try:
        r = requests.post(ep, data={'data': Q}, timeout=180,
                          headers={'User-Agent': 'Mozilla/5.0 (property-research)'})
        if r.status_code == 200:
            j = r.json()
            break
        print(ep, 'HTTP', r.status_code, r.text[:100], flush=True)
    except Exception as e:
        print(ep, 'ERR', str(e)[:80], flush=True)
    time.sleep(20)
if j is None:
    raise SystemExit('OVERPASS_ALL_FAIL')
els = j.get('elements', [])
print('elements', len(els), flush=True)
# 1) route relations: 哪些是台北捷運
tp_routes = set()
for e in els:
    if e['type'] == 'relation':
        tg = e.get('tags') or {}
        net = (tg.get('network') or '') + (tg.get('operator') or '')
        if '台北捷運' in net or 'Taipei Metro' in net or '臺北捷運' in net:
            tp_routes.add(e['id'])
print('taipei-metro route rels', len(tp_routes), flush=True)
# 2) 站節點: parent route 屬北捷的才收
stations = {}
for e in els:
    if e['type'] != 'node':
        continue
    tg = e.get('tags') or {}
    name = tg.get('zh') or tg.get('name') or ''
    if not name:
        continue
    stations[e['id']] = {'id': e['id'], 'name': name, 'lat': e['lat'], 'lon': e['lon'], 'ok': False}
for e in els:
    if e['type'] == 'relation' and e['id'] in tp_routes:
        for m in e.get('members', []):
            if m['type'] == 'node' and m['ref'] in stations:
                stations[m['ref']]['ok'] = True
sel = [s for s in stations.values() if s['ok'] and not s['name'].startswith('A')]
# 站名去「站」尾
for s in sel:
    if s['name'].endswith('站'):
        s['name'] = s['name'][:-1]
sel.sort(key=lambda x: x['name'])
json.dump(sel, open(OUT + '/stations6a.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('STATIONS', len(sel))
print('sample:', [s['name'] for s in sel[:12]])
names = {s['name'] for s in sel}
for probe in ('西門', '動物園', '南港展覽館', '新店', '新北产业园区'):
    print(probe, 'in' if probe in names else 'OUT')
