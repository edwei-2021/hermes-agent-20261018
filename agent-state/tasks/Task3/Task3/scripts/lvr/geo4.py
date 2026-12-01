#!/usr/bin/env python3
import json, urllib.request, urllib.parse, time
G=json.load(open('/home/kevin/.hermes/cache/scratch/ks_geo_v2.json'))
def nom(q, bounded=True):
    p={'q':q,'format':'jsonv2','limit':3,'accept-language':'zh-TW'}
    if bounded: p.update({'viewbox':'120.05,22.65,120.85,23.05','bounded':'1'})
    req=urllib.request.Request('https://nominatim.openstreetmap.org/search?'+urllib.parse.urlencode(p),
        headers={'User-Agent':'hermes-property-research/1.0'})
    d=json.load(urllib.request.urlopen(req, timeout=20)); time.sleep(1.15)
    return [(float(x['lat']),float(x['lon']),x['display_name']) for x in d]
tries={
 '台積電22廠(楠梓)':['台積電 楠梓','台積電楠梓廠','台積電22廠'],
 '臨廣產業園區(小港)':['臨廣產業園區','臨廣產業園區 小港'],
 '高雄生技園區(小港)':['高雄生技園區','生技園區 小港'],
 '路竹工業區':['路竹工業區','路竹科學工業區'],
 '中鋼(小港)':['中國鋼鐵','中鋼公司 小港'],
 '南科高雄園區(楠梓)':['高雄科學園區','南科 高雄'],
}
for name,qs in tries.items():
    got=None
    for q in qs:
        try: res=nom(q)
        except Exception as e: print('ERR',q,e); continue
        print(name,'|',q,'->',[(round(r[0],4),round(r[1],4),r[2][:36]) for r in res])
        if res: got=(res[0][0],res[0][1],res[0][2]); break
    if got: G['fac'][name]=got
json.dump(G, open('/home/kevin/.hermes/cache/scratch/ks_geo_v2.json','w'), ensure_ascii=False, indent=1)
print('saved')
