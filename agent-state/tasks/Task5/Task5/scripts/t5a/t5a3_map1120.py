# 任務5A-3 互動地圖：Leaflet HTML（自開）＋ Google My Maps KML
import json, os, csv
D = os.path.expanduser('~/Task5/data/t5a')
OUT = os.path.expanduser('~/HousePurchase')
rows = json.load(open(D + '/map5a3_1120.json', encoding='utf-8'))
mrt = [r for r in csv.DictReader(open(os.path.expanduser('~/CommonTasks/mrt/mrt_stations.csv'), encoding='utf-8'))]

def esc(s):
    return (str(s) or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')

DATA = json.dumps(rows, ensure_ascii=False)
MRTD = json.dumps([{'n': r['name'], 'la': float(r['latitude']), 'lo': float(r['longitude'])} for r in mrt], ensure_ascii=False)

html = """<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>任務5A-3｜低樓層公寓與低公設電梯 全部地圖（2026-11-20 重跑）</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>
html,body{margin:0;height:100%;font-family:-apple-system,'PingFang TC','Microsoft JhengHei',sans-serif}
#map{position:absolute;inset:0}
.bar{position:absolute;top:8px;left:60px;z-index:900;background:#fff;padding:6px 10px;border-radius:8px;box-shadow:0 1px 6px rgba(0,0,0,.3);font-size:13px}
.pop{font-size:13px;line-height:1.5;max-width:320px}
.pop b{font-size:14px}.pop a{color:#0a58ca}
.tagA{color:#1565c0;font-weight:700}.tagB{color:#e65100;font-weight:700}
table{border-collapse:collapse}td{padding:1px 6px 1px 0;vertical-align:top}
</style></head><body>
<div class="bar"><b>任務5A-3</b>　<span class="tagA">● 公寓1-3樓(≥20坪)</span>　<span class="tagB">● 電梯・公設比≤20%或未登規格＞19坪</span>　全部｜每坪≤115萬｜红点=已下架｜金框=本輪新增｜點marker展開細節</div>
<div id="map"></div>
<script>
const D = __DATA__;
const M = __MRTD__;
const map = L.map('map').setView([25.04, 121.53], 12);
L.tileLayer('https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png',
  {attribution:'&copy; OpenStreetMap &copy; CARTO', maxZoom:19}).addTo(map);
function popup(r){
  const c = r.grp==='A' ? 'tagA' : 'tagB';
  const g = (r.grp==='A'?'公寓 1-3 樓':(r.ns?'電梯・未登共用部分規格(＞19坪)':'電梯・公設比'+(r.ratio!=null?r.ratio+'%':'')));
  let t = `<div class="pop"><b>${r.id}</b> <span class="${c}">${g}</span>${r.new&&!r.dead?' <span style="color:#b8860b;font-weight:700">【本輪新增】</span>':''}<br><b>${r.t||''}</b><table>`;
  t += `<tr><td>地址</td><td>${r.addr}</td></tr>`;
  t += `<tr><td>開價</td><td>${r.price.toLocaleString()} 萬｜每坪 ${r.unit.toLocaleString()} 元｜權狀 ${r.qz} 坪</td></tr>`;
  t += `<tr><td>樓層/屋齡</td><td>${r.floor}｜${r.age}</td></tr>`;
  if(r.pub!=null) t += `<tr><td>共用部分</td><td>${r.pub} 坪（公設比 ${r.ratio}%）</td></tr>`;
  else if(r.ns) t += `<tr><td>共用部分</td><td>掛牌頁未登規格（權狀＞19坪列入）</td></tr>`;
  t += `<tr><td>最近捷運</td><td>🚇 ${r.mrt}｜直線 ${r.mrt_m!=null?r.mrt_m.toLocaleString():'?'} 公尺</td></tr>`;
  t += `<tr><td>591</td><td><a href="${r.url}" target="_blank">開啟掛牌頁</a>　<a href="https://www.google.com/maps?q=${r.lat},${r.lng}" target="_blank">Google Maps</a></td></tr></table></div>`;
  return t;
}
function icon(grp,dead,new){
  const col = dead ? '#c62828' : (grp==='A' ? '#1565c0' : '#e65100');
  const bd = (!dead && new) ? '3px solid #f9a825' : '2px solid #fff';
  return L.divIcon({className:'',html:`<div style="background:${col};width:14px;height:14px;border-radius:50%;border:${bd};box-shadow:0 0 3px rgba(0,0,0,.5)"></div>`,iconSize:[14,14],iconAnchor:[7,7]});
}
const gA=L.layerGroup(), gB=L.layerGroup();
D.forEach(r=>{(r.grp==='A'?gA:gB).addLayer(L.marker([r.lat,r.lng],{icon:icon(r.grp,r.dead,r.new)}).bindPopup(popup(r),{maxWidth:340}));});
const gM=L.layerGroup();
M.forEach(s=>{gM.addLayer(L.circleMarker([s.la,s.lo],{radius:3,color:'#2e7d32',fillOpacity:1}).bindTooltip(s.n));});
gA.addTo(map); gB.addTo(map);
L.control.layers(null,{'公寓 1-3 樓 ('+D.filter(r=>r.grp==='A').length+')':gA,'電梯・低公設 ('+D.filter(r=>r.grp==='B').length+')':gB,'捷運站 113':gM},{collapsed:false}).addTo(map);
</script></body></html>"""
html = html.replace('__DATA__', DATA).replace('__MRTD__', MRTD)
f1 = OUT + '/任務5A-1120重跑-互動地圖-2026-11-20.html'
open(f1, 'w', encoding='utf-8').write(html)

def kmlesc(s):
    return esc(s).replace("'", '&apos;')

def placemark(r):
    g = '公寓1-3樓(≥20坪)' if r['grp'] == 'A' else ('電梯・未登規格(＞19坪)' if r.get('ns') else (f"電梯・公設比{r['ratio']}%" if r.get('ratio') is not None else '電梯'))
    color = 'ff808080' if r.get('dead') else ('ff25a8f9' if r.get('new') else ('ff5600ff' if r['grp'] == 'A' else 'ff0050e6'))  # KML aabbggrr: dead灰 new金 A藍 B橘
    desc = (f"<b>{r['id']}</b>｜{g}<br>主題：{kmlesc(r['t'])}<br>{kmlesc(r['addr'])}<br>"
            f"開價 {r['price']:,.0f} 萬｜每坪 {r['unit']:,} 元｜權狀 {r['qz']} 坪<br>"
            f"樓層 {kmlesc(r['floor'])}｜屋齡 {kmlesc(r['age'])}<br>"
            f"最近捷運：{kmlesc(r['mrt'])} 直線約 {r['mrt_m']:,} 公尺<br>"
            f"<a href='{r['url']}' target='_blank'>591 掛牌頁</a>")
    return (f"<Placemark><name>{r['id']}｜{kmlesc(r['addr'])}{'｜【本輪新增】' if r.get('new') and not r.get('dead') else ''}</name><description><![CDATA[{desc}]]></description>"
            f"<Style><IconStyle><color>{color}</color><scale>1.1</scale>"
            f"<Icon><href>http://maps.google.com/mapfiles/kml/paddle/blu-blank.png</href></Icon></IconStyle></Style>"
            f"<Point><coordinates>{r['lng']},{r['lat']},0</coordinates></Point></Placemark>")

kml = ('<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
       '<name>任務5A-3 低樓層公寓與低公設電梯 全部（2026-11-20 重跑）</name>'
       + ''.join(placemark(r) for r in rows) + '</Document></kml>')
f2 = OUT + '/任務5A-1120重跑-地圖-2026-11-20.kml'
open(f2, 'w', encoding='utf-8').write(kml)
print('HTML_DONE', f1, os.path.getsize(f1))
print('KML_DONE', f2, os.path.getsize(f2), 'placemarks', kml.count('<Placemark>'))
