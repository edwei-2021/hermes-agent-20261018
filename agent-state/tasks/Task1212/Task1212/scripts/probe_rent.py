import json, urllib.request, urllib.parse
# 591 租屋 BFF：region 4=新竹市, type=2 套房/分租套房等
H={'User-Agent':'Mozilla/5.0','Referer':'https://rent.591.com.tw/','Accept':'application/json'}
for p in [
    {'shType':'list','region':4,'type':'5','section':'','firstRow':'1','lastRow':'20'},
    {'shType':'list','region':4,'type':'5','firstRow':'1','lastRow':'20'},
    {'shType':'list','regionid':4,'type':'5','category':'3','firstRow':'1','lastRow':'20'},
]:
    url='https://bff-rent.591.com.tw/v1/web/rent/list?'+urllib.parse.urlencode(p)
    try:
        d=json.loads(urllib.request.urlopen(urllib.request.Request(url,headers=H),timeout=15).read())
        data=d.get('data') or {}
        lst=data.get('house_list') or data.get('list') or []
        print('OK', p, 'total=', data.get('total'), 'n=', len(lst))
        if lst:
            it=lst[0]
            print(' keys:', sorted(it.keys())[:30])
            print(' sample:', {k:it.get(k) for k in ('houseid','title','type','type_name','room','area','price','street_name','section_name','build_purpose','kind')})
        break
    except Exception as e:
        print('FAIL', p, str(e)[:70])
