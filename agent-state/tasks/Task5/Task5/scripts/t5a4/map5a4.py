# 任務5A-4 地圖：Leaflet 單檔 HTML（中心、591售、信義售、指定案、591租）
import json, os
D = os.path.expanduser('~/Task5/data/t5a4/')
def L(f): return json.load(open(D + f, encoding='utf-8'))
pins = json.load(open(D + 'pin_cache.json'))
RENTPIN = {}
for ln in open(os.path.expanduser('~/Task5/data/t5a1120/rent_live_pool.jsonl'), encoding='utf-8'):
    try: d = json.loads(ln)
    except: continue
    if d.get('lat') and d.get('lng'): RENTPIN[str(d.get('id') or d.get('houseid'))] = [d['lat'], d['lng']]
sale, rent, ssale = L('sale591_300m.json'), L('rent591_300m.json'), L('sinyi_sale_300m.json')
pts = [{'lat': 25.0517485, 'lng': 121.5433763, 'c': '#ff2d2d', 'r': 9, 't': '中心 合江街55巷31號'}]
for x in sale:
    p = pins.get(str(x['id']))
    if p: pts.append({'lat': p[0], 'lng': p[1], 'c': '#1a73e8', 'r': 7, 't': f"591售 {x['id']}｜{x['總價萬']}萬｜{x['地址']}｜{x['距離m']}m"})
extra = {'5152MB': (25.059748, 121.539646, '信義5152MB 2,480萬 966m(指定)'), '1906UZ': (25.059223, 121.539971, '信義1906UZ 3,488萬 900m(指定)')}
for k, (la, lg, t) in extra.items():
    pts.append({'lat': la, 'lng': lg, 'c': '#ff2d2d', 'r': 7, 't': t})
sd = {}
for ln in open(os.path.expanduser('~/Task5/data/t5a4/sy_detail_t5a4.jsonl'), encoding='utf-8'):
    try: d = json.loads(ln)
    except: continue
    if d.get('lat'): sd[str(d.get('code'))] = d
for x in ssale:
    v = sd.get(str(x['code']))
    if v: pts.append({'lat': v['lat'], 'lng': v['lng'], 'c': '#00a651', 'r': 7, 't': f"信義售 {x['code']}｜{x['價格萬']}萬｜{(x.get('地址') or '')[:30]}｜{x['距離m']}m"})
for x in rent:
    p = pins.get(str(x['id']))
    if not p:
        p = RENTPIN.get(str(x['id']))
    if p: pts.append({'lat': p[0], 'lng': p[1], 'c': '#f5a623', 'r': 4, 't': f"591租 {x['id']}｜{x['月租']}元/月｜{x['地址']}｜{x['距離m']}m"})
html = """<!DOCTYPE html><html><head><meta charset='utf-8'><title>任務5A-4 合江街55巷31號 300m</title>
<link rel='stylesheet' href='https://unpkg.com/leaflet@1.9.4/dist/leaflet.css'>
<script src='https://unpkg.com/leaflet@1.9.4/dist/leaflet.js'></script></head>
<body style='margin:0'><div id='m' style='height:100vh'></div><script>
var P=%s;
var m=L.map('m').setView([25.0517,121.5425],15);
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',{attribution:'OSM'}).addTo(m);
L.circle([25.0517485,121.5433763],{radius:300,color:'#ff2d2d',weight:1,fill:false}).addTo(m);
P.forEach(function(p){L.circleMarker([p.lat,p.lng],{radius:p.r,color:p.c,fillColor:p.c,fillOpacity:.75}).addTo(m).bindPopup(p.t);});
</script></body></html>""" % json.dumps(pts, ensure_ascii=False)
fp = os.path.expanduser('~/HousePurchase/任務5A-4-地圖-2026-11-21.html')
open(fp, 'w', encoding='utf-8').write(html)
print(fp, len(pts), 'points')
