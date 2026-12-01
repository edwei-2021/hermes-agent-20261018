# 任務6A 地圖：Leaflet HTML + KML（物件點＋最近站800m圈）
import json, os
from datetime import date
from collections import defaultdict

OUT = os.path.expanduser('~/Task6/data/6a')
TODAY = date.today().isoformat()
data = json.load(open(OUT + '/filter6a.json'))
rows = [k for k in data['rows'] if k.get('dist') is not None and k['dist'] <= 800]
rows.sort(key=lambda x: x['dist'])
sts = [s for s in json.load(open(OUT + '/stations6a.json')) if s.get('scope')]

units = defaultdict(list)
for r in rows:
    key = (round(r['lat'], 5), round(r['lng'], 5), r.get('price'), round(r.get('qz') or 0, 1))
    units[key].append(r)
ukeys = sorted(units, key=lambda k: min(x['dist'] for x in units[k]))

pts = []
for kk in ukeys:
    rs = units[kk]
    r0 = min(rs, key=lambda x: x['dist'])
    pts.append({
        'id': '、'.join(str(x['id']) for x in rs), 'addr': r0.get('addr') or r0.get('address') or '',
        'lat': r0['lat'], 'lng': r0['lng'], 'dist': r0['dist'], 'st': r0['station'],
        'lines': '/'.join(r0['lines']), 'price': r0.get('price'), 'qz': r0.get('qz'),
        'kind': 'strong' if any(x['kind'] == 'strong' for x in rs) else 'weak',
        'src': r0['src'][0][1], 'url': f'https://sale.591.com.tw/home/house/detail/2/{r0["id"]}.html'})

# 只畫有物件落入800m的站
near = {}
for p in pts:
    near[p['st']] = p
st_used = [s for s in sts if s['name'] in near]

HTML = f'''<!DOCTYPE html><html><head><meta charset="utf-8">
<title>任務6A 北市捷運800m四樓頂加公寓 {TODAY}</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>html,body,#m{{height:100%;margin:0}} .lbl{{font:11px sans-serif;white-space:nowrap}}</style>
</head><body><div id="m"></div><script>
var pts={json.dumps(pts, ensure_ascii=False)};
var sts={json.dumps(st_used, ensure_ascii=False)};
var map=L.map('m').setView([25.04,121.53],12);
L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{{z}}/{{y}}/{{x}}',{{attribution:'esri'}}).addTo(map);
L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png',{{opacity:0.35,attribution:'osm'}}).addTo(map);
sts.forEach(function(s){{
  L.circle([s.lat,s.lon],{{radius:800,color:'#2277ff',weight:1,fillOpacity:0.05}}).addTo(map);
  L.circleMarker([s.lat,s.lon],{{radius:4,color:'#2277ff',fillColor:'#2277ff',fillOpacity:1}})
   .bindTooltip(s.name+'（'+s.lines.join('/')+'）',{{permanent:true,direction:'top',className:'lbl'}}).addTo(map);
}});
pts.forEach(function(p){{
  var c=p.kind==='strong'?'#e6a800':'#999999';
  L.circleMarker([p.lat,p.lng],{{radius:7,color:c,weight:2,fillColor:c,fillOpacity:0.8}})
   .bindPopup('<b>'+p.id+'</b>｜'+p.addr+'<br>權狀'+p.qz+'坪｜'+p.price+'萬<br>最近站：'+p.st+'（'+p.lines+'）'+p.dist+'m<br>'+p.src+'<br><a href="'+p.url+'" target="_blank">591 連結</a>')
   .addTo(map);
}});
</script></body></html>'''
hpath = os.path.expanduser(f'~/Task6/任務6A-台北市-捷運800m頂加四樓公寓-{TODAY}.html')
open(hpath, 'w', encoding='utf-8').write(HTML)

def kesc(s):
    return (str(s) or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

folders = defaultdict(list)
for p in pts:
    folders[p['st']].append(p)
kml = ['<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document>',
       f'<name>任務6A 北市捷運800m四樓頂加公寓 {TODAY}</name>']
for st, ps in folders.items():
    s0 = ps[0]
    kml.append(f'<Folder><name>{kesc(st)}（{kesc(s0["lines"])}）半徑800m圈內 {len(ps)} 件</name>')
    kml.append(f'<Placemark><name>最近站：{kesc(st)}</name><Point><coordinates>{s0["lng"]},{s0["lat"]},0</coordinates></Point></Placemark>')
    for p in ps:
        col = 'ff00a8e6' if p['kind'] == 'strong' else 'ff808080'
        kml.append(
            f'<Placemark><name>{kesc(p["id"])}｜{p["price"]}萬｜{p["dist"]}m</name>'
            f'<description>{kesc(p["addr"])}｜權狀{p["qz"]}坪｜{kesc(p["src"])}｜<a href="{p["url"]}">591</a></description>'
            f'<Style><IconStyle><color>{col}</color><scale>1.1</scale></IconStyle></Style>'
            f'<Point><coordinates>{p["lng"]},{p["lat"]},0</coordinates></Point></Placemark>')
    kml.append('</Folder>')
kml.append('</Document></kml>')
kpath = os.path.expanduser(f'~/Task6/任務6A-台北市-捷運800m頂加四樓公寓-{TODAY}.kml')
open(kpath, 'w', encoding='utf-8').write('\n'.join(kml))
print('MAP_DONE', hpath)
print('KML_DONE', kpath, len(pts), 'units', len(folders), 'stations')
