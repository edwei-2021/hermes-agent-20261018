# 5A-4c：信義套房≤10坪 → 詳情頁 pin（SSR lat/lng）→ sy3k.json
import json, os, re, sys, time, requests
sys.path.insert(0, os.path.expanduser('~/Task5/scripts/t5a4b'))
import geolib2 as G
B = os.path.expanduser('~/Task5/data/t5a4c')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'}
rows = [json.loads(l) for l in open(os.path.expanduser('~/Task3/data/sinyi/台北市_rent.jsonl'), encoding='utf-8')]
su = [r for r in rows if '套房' in (str(r.get('title') or '') + str(r.get('address') or '')) and (r.get('ping') or 99) <= 10]
out = []
for r in su:
    lat = lng = None
    try:
        h = requests.get(r['url'], headers=H, timeout=20).text
        mla = re.search(r'"lat(?:itude)?"[^0-9]{0,8}(2[2-5]\.[0-9]{3,})', h) or re.search(r'lat[^0-9]{0,5}(2[2-5]\.[0-9]{3,})', h)
        mlo = re.search(r'"lng(?:itude)?"[^0-9]{0,8}(12[0-1]\.[0-9]{3,})', h) or re.search(r'lng[^0-9]{0,5}(12[0-1]\.[0-9]{3,})', h)
        if mla and mlo:
            lat, lng = float(mla.group(1)), float(mlo.group(1))
    except Exception: pass
    rec = dict(r)
    if lat:
        d = G.dist(lat, lng)
        rec['lat'], rec['lng'], rec['how'], rec['距離m'] = lat, lng, '詳情頁pin', round(d)
        print('GEO', r['code'], r.get('district'), rec['距離m'], flush=True)
        if d <= 3000: out.append(rec)
    else:
        rec['距離m'] = None
        print('NO GEO', r['code'], r.get('address'), flush=True)
    time.sleep(0.6)
out.sort(key=lambda x: x.get('距離m') or 9e9)
json.dump(out, open(B + '/sy3k.json', 'w'), ensure_ascii=False)
print('sy in 3km:', len(out), '/', len(su))
