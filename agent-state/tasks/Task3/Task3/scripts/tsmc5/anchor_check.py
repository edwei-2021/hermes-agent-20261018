# 查南科北路門牌 + wikidata 座標替代來源
import sqlite3, json, urllib.request
from doorlib import DB, tm2_to_wgs
con = sqlite3.connect(DB)
r = con.execute("SELECT e,n,hao,code FROM door WHERE road='南科北路' ORDER BY CAST(hao AS INT) LIMIT 8").fetchall()
print('南科北路 smallest hao:', r)
for e, n, hao, code in r[:3]:
    print(hao, code, tm2_to_wgs(e, n))
u = ('https://zh.wikipedia.org/w/api.php?action=query&format=json&prop=coordinates'
     '&redirects=1&titles=' + urllib.parse.quote('台積電晶圓第18廠|台積電晶圓第14廠'))
try:
    d = json.loads(urllib.request.urlopen(u, timeout=20).read())['query']['pages']
    for p in d.values():
        print('wiki:', p['title'], [(c['lat'], c['lon']) for c in p.get('coordinates', [])])
except Exception as ex:
    print('wiki fail:', ex)
