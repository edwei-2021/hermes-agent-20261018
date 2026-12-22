import json, urllib.request, urllib.parse, time
def post(url, qq, ua):
    try:
        req=urllib.request.Request(url, data=('data='+urllib.parse.quote(qq)).encode(),
                                   headers={'User-Agent':ua})
        return urllib.request.urlopen(req, timeout=40).read().decode('utf-8','replace')
    except Exception as e:
        print(url.split('/')[2], 'FAIL', str(e)[:70]); return None
qq=('[out:json][timeout:35];'
    '(way["highway"]["name"~"水田"](24.78,120.92,24.85,121.00);'
    'node["addr:street"~"水田"](24.78,120.92,24.85,121.00););out geom 80;')
for url in ['https://overpass.kumi.systems/api/interpreter',
            'https://overpass.private.coffee/api/interpreter',
            'https:///maps.mail.ru-fake']:
    if 'fake' in url: continue
    r=post(url, qq, 'task1212/1.0')
    if r and r.strip().startswith('{'):
        d=json.loads(r)
        els=d.get('elements',[])
        print(url.split('/')[2], 'elements:', len(els))
        json.dump(d, open('/home/kevin/Task1212/data/osm_shuitian.json','w'))
        for e in els:
            t=e.get('tags',{})
            if e['type']=='way':
                pts=e.get('geometry',[])
                if pts: print(' WAY',e['id'],t.get('name'),t.get('highway'),
                              '起',round(pts[0]['lat'],5),round(pts[0]['lon'],5),
                              '迄',round(pts[-1]['lat'],5),round(pts[-1]['lon'],5))
            else:
                print(' NODE',e['id'],round(e['lat'],5),round(e['lon'],5),
                      t.get('addr:street'),t.get('addr:housenumber',''))
        break
