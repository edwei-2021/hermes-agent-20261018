# 覆核：21029126 落在哪一筆更新地區多邊形(OBJECTID)＋21213929 分級
import json
from math import radians,sin,cos,atan2,sqrt

def pip(pt,poly):
    x,y=pt; inside=False; n=len(poly)
    for i in range(n):
        x1,y1=poly[i]; x2,y2=poly[(i+1)%n]
        if (y1>y)!=(y2>y) and x<(x2-x1)*(y-y1)/(y2-y1)+x1: inside=not inside
    return inside

ua=json.load(open('/home/kevin/Task5/data/t5a1120/ua_polygons.json',encoding='utf-8'))
feat=ua if isinstance(ua,list) else ua.get('features',ua)
tgt=(121.5260775,25.0586042)  # lon,lat 5A-21029126
for f in feat:
    a=f.get('attributes',{}); g=f.get('geometry') or {}
    rings=g.get('rings') or []
    for ring in rings:
        if pip(tgt,[(p[0],p[1]) for p in ring]):
            print('命中 OBJECTID=',a.get('OBJECTID'),'案號=',a.get('PROJNUM'),'PLANLEV=',a.get('PLANLEV'),'描述=',a.get('PLANDES'))
            break

t=json.load(open('/home/kevin/Task5/data/t5a1120/1110a1120_tiered.json',encoding='utf-8'))
for cid in ('21213929','21172145','21029126'):
    x=[i for i in t if str(i['id'])==cid]
    if x: print(cid,'tier=',x[0]['tier'],'addr=',x[0]['addr'],'sect=',x[0].get('sect'))
