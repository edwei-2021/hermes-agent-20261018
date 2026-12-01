#!/usr/bin/env python3
import json, urllib.request, urllib.parse, time
G=json.load(open('/home/kevin/.hermes/cache/scratch/ks_geo_v2.json'))
def nom(q):
    p={'q':q,'format':'jsonv2','limit':1,'accept-language':'zh-TW','viewbox':'120.05,22.65,120.85,23.05','bounded':'1'}
    req=urllib.request.Request('https://nominatim.openstreetmap.org/search?'+urllib.parse.urlencode(p),
        headers={'User-Agent':'hermes-property-research/1.0'})
    d=json.load(urllib.request.urlopen(req, timeout=20)); time.sleep(1.15)
    return (float(d[0]['lat']),float(d[0]['lon']),d[0]['display_name']) if d else None
F={}
F['台積電22廠(南科楠梓園區)']=nom('高雄市楠梓區園區北路') or nom('高雄市楠梓區宏毅二路')
F['南科路竹園區']=G['fac'].get('南科高雄園區(楠梓)')
F['楠梓科技產業園區(舊加工區)']=G['fac'].get('楠梓加工區')
F['臨廣科技園區(前鎮新生路)']=nom('高雄市前鎮區新生路248號') or nom('高雄市前鎮區漁港路')
F['高雄臨海工業區(小港)']=nom('高雄市小港區大業北路37號') or nom('高雄市小港區大業北路')
F['前鎮科技產業園區']=G['fac'].get('前鎮科技產業園區')
F['小港機場']=G['fac'].get('小港機場')
F['林園工業區']=G['fac'].get('林園工業區')
F['仁大產業園區(大社/仁武)']=G['fac'].get('大社工業區')
F['中鋼(小港)']=nom('高雄市小港區中正三路') or nom('高雄市小港區中正路')
F['蓮池潭(左營)']=G['fac'].get('蓮池潭(左營)')
F['澄清湖(鳥松)']=G['fac'].get('澄清湖(大社)')
F['佛光山(大樹)']=G['fac'].get('佛光山(大樹)')
F['壽山國家自然公園']=G['fac'].get('壽山/左營軍港')
F['左營高鐵站']=G['fac'].get('左營高鐵站')
F['美麗島站(市中心)']=G['fac'].get('美麗島站(前金)')
F['高雄科學園區(楠梓加昌路)']=nom('高雄市楠梓區加昌路600號') or nom('高雄市楠梓區加昌路')
G['fac2']={k:v for k,v in F.items() if v}
for k,v in F.items(): print(k, '->', (round(v[0],4),round(v[1],4),v[2][:40]) if v else 'MISS')
json.dump(G, open('/home/kevin/.hermes/cache/scratch/ks_geo_v2.json','w'), ensure_ascii=False, indent=1)
print('saved', len(G['fac2']))
