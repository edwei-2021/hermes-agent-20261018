#!/usr/bin/env python3
import json, urllib.request, urllib.parse, time, re, os
CACHE='/home/kevin/.hermes/cache/scratch/geo_cache.json'
geo=json.load(open(CACHE)) if os.path.exists(CACHE) else {}
UA={'User-Agent':'hermes-property-research/1.0 (contact: local agent)'}
VB='120.05,22.65,120.85,23.05'  # Kaohsiung bbox viewbox bias
def nom(q, retries=1):
    p=urllib.parse.urlencode({'q':q,'format':'jsonv2','limit':1,'viewbox':VB,'accept-language':'zh-TW'})
    url='https://nominatim.openstreetmap.org/search?'+p
    try:
        req=urllib.request.Request(url, headers=UA)
        d=json.load(urllib.request.urlopen(req, timeout=20))
        if d: return (float(d[0]['lat']), float(d[0]['lon']), d[0]['display_name'])
    except Exception as e:
        print('ERR', q, e)
    return None
def geocode(q):
    if q in geo: return geo[q]
    r=nom(q)
    if not r:
        r=nom(q.replace('高雄市',''))
    geo[q]=r
    time.sleep(1.15)
    return r
FAC=[('台積電22廠(楠梓)','台積電22廠 楠梓'),
     ('南科高雄園區(楠梓)','南部科學園區高雄園區'),
     ('楠梓加工區','楠梓加工出口區'),
     ('前鎮科技產業園區','前鎮科技產業園區'),
     ('臨廣產業園區(小港)','臨廣產業園區'),
     ('高雄生技園區(小港)','高雄生技園區'),
     ('小港機場','小港國際機場'),
     ('林園工業區','林園工業區'),
     ('大社工業區','大社工業區'),
     ('仁武產業園區','仁武產業園區'),
     ('路竹工業區','路竹工業區'),
     ('中鋼(小港)','中鋼公司'),
     ('蓮池潭(左營)','蓮池潭'),
     ('澄清湖(大社)','澄清湖'),
     ('佛光山(大樹)','佛光山'),
     ('壽山/左營軍港','壽山 左營'),
     ('左營高鐵站','左營高鐵站'),
     ('美麗島站(前金)','美麗島站')]
T=json.load(open('/home/kevin/.hermes/cache/scratch/ks_targets_v2.json'))
def tquery(r, kind):
    dist=r['dist']
    if kind=='H':
        road=re.sub(r'\d+巷$|號$','', r.get('road') or '')
        road=r.get('road') or ''
        road=re.sub(r'(\d+巷)(\d+弄).*$','\\1',road)
        return f"高雄市{dist}{road}" if road else f"高雄市{dist}"
    t=r.get('title') or ''
    m=re.search(r'([\u4e00-\u9fa5]{2,6}(?:路|街|大道))', t)
    return f"高雄市{dist}{m.group(1)}" if m else f"高雄市{dist}"
out={'fac':{},'H':[],'L':[]}
for name,q in FAC:
    r=geocode(q)
    out['fac'][name]=r
    print('FAC', name, '->', (r[0],r[1]) if r else None, (r[2][:40] if r else ''))
for kind in ('H','L'):
    for r in T[kind]:
        q=tquery(r,kind)
        g=geocode(q)
        out[kind].append({**r,'geo_q':q,'geo':g})
        print(kind, r['dist'], q, '->', (round(g[0],4),round(g[1],4)) if g else 'FAIL')
json.dump(out, open('/home/kevin/.hermes/cache/scratch/ks_geo_v2.json','w'), ensure_ascii=False, indent=1)
json.dump(geo, open(CACHE,'w'), ensure_ascii=False)
print('saved')
