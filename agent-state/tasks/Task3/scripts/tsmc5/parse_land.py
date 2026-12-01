# 解析土地掃描檔（總價表 a=總價,b=面積,c=單價；單價表 a=單價,b=總價,c=面積）
import json, os, re

D = os.path.expanduser
out = []
for city, f in [('台南市', '~/HousePurchase/正常銷售土地-台南市-2026-10-30.md'),
                ('高雄市', '~/HousePurchase/正常銷售土地-高雄市-2026-10-30.md')]:
    txt = open(D(f)).read()
    dist = None; mode = None; seen = {}
    for line in txt.splitlines():
        m = re.match(r'## (\S+?)（', line)
        if m: dist = m.group(1); continue
        if '總價最低' in line: mode = 'p'; continue
        if '單價最低' in line: mode = 'u'; continue
        m = re.match(r'\| \d+ \| ([0-9,.]+) \| ([0-9,.]+) \| ([0-9,.]+) \| (.+?) \| (https://land\.591\.com\.tw/sale/\d+)', line)
        if not m or not dist: continue
        a, b, c = (float(x.replace(',', '')) for x in m.groups()[:3])
        title, url = m.group(4), m.group(5)
        if mode == 'p': price, ping, unit = a, b, c
        else: unit, price, ping = a, b, c
        if abs(price / ping - unit) / unit > 0.25: continue
        if url not in seen:
            seen[url] = {'city': city, 'district': dist, 'title': title[:40], 'url': url,
                         'price': price, 'ping': ping, 'unit': round(price / ping, 3)}
    out.extend(seen.values())
    print(city, 'unique land:', len(seen))
json.dump(out, open(D('~/.hermes/cache/scratch/tsmc5/land.json'), 'w'), ensure_ascii=False)

# 候選區（區中心→最近廠 ≤8.5km）
import math, subprocess, time
geo = json.load(open(D('~/.hermes/cache/scratch/tsmc15/geo.json')))
ANCH = {'台南市': [(23.11450, 120.27483), (23.11607, 120.26145)],
        '高雄市': [(22.70975, 120.31354)]}
def hav(a, b):
    p = math.pi / 180
    x = math.sin((b[0]-a[0])*p/2)**2 + math.cos(a[0]*p)*math.cos(b[0]*p)*math.sin((b[1]-a[1])*p/2)**2
    return 2 * 6371 * math.asin(math.sqrt(x))
cands = []
for city in ('台南市', '高雄市'):
    for dist in sorted({r['district'] for r in out if r['city'] == city}):
        q = city + dist
        pt = geo.get(q)
        if pt is None:
            url = 'https://nominatim.openstreetmap.org/search?format=json&limit=1&q=' + subprocess.run(
                ['python3', '-c', f'import urllib.parse;print(urllib.parse.quote({q!r}))'],
                capture_output=True, text=True).stdout.strip()
            try:
                j = json.loads(subprocess.run(['curl', '-sS', '-A', 'hermes/1.0', url],
                          capture_output=True, text=True, timeout=30).stdout)
                pt = (float(j[0]['lat']), float(j[0]['lon'])) if j else None
            except Exception:
                pt = None
            geo[q] = pt; time.sleep(1.2)
        if not pt or hav(pt, (23.5, 120.5)) > 100: continue
        k = min(hav(pt, a) for a in ANCH[city])
        if k <= 8.5:
            cands.append((city, dist, round(k, 1)))
json.dump(geo, open(D('~/.hermes/cache/scratch/tsmc15/geo.json'), 'w'))
json.dump(cands, open(D('~/.hermes/cache/scratch/tsmc5/land_cand.json'), 'w'), ensure_ascii=False)
print('候選區:', cands)
