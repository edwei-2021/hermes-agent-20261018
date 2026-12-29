import requests, json
UA={'User-Agent':'Mozilla/5.0 Chrome/131','Referer':'https://sale.591.com.tw/'}
r=requests.get('https://bff-house.591.com.tw/v1/web/sale/list?type=2&category=1&regionid=1&keys=%E9%BE%8D%E6%B1%9F%E8%B7%AF215&firstRow=0&shType=list&sort=1',headers=UA,timeout=25)
j=r.json()
d=j.get('data') or {}
print('keys',list(j.keys()),'| data keys',list(d.keys())[:12])
lst=d.get('list') or d.get('items') or []
print('total',d.get('totalRows'),'n',len(lst))
if lst:
    e=lst[0]
    print('item keys',list(e.keys())[:30])
    print(json.dumps(e,ensure_ascii=False)[:600])
