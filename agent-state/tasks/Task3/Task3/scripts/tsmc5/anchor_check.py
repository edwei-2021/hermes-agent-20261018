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
    # 12-28 Ed 鐵令：所有對外 request 必帶 header（禁裸 UA）
    req = urllib.request.Request(u, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/129.0 Safari/537.36"})
    d = json.loads(urllib.request.urlopen(req, timeout=20).read())['query']['pages']
    for p in d.values():
        print('wiki:', p['title'], [(c['lat'], c['lon']) for c in p.get('coordinates', [])])
except Exception as ex:
    print('wiki fail:', ex)
