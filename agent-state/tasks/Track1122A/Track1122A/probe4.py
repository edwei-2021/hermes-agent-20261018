import requests, json, urllib.parse
UA={'User-Agent':'Mozilla/5.0 Chrome/131','Referer':'https://sale.591.com.tw/'}
def q(**kw):
    p={'type':2,'category':1,'regionid':1,'firstRow':0,'shType':'list','sort':1}
    p.update(kw)
    r=requests.get('https://bff-house.591.com.tw/v1/web/sale/list',params=p,headers=UA,timeout=25)
    j=r.json(); d=j.get('data') or {}
    hl=d.get('house_list') or []
    return r.status_code, j.get('status'), len(hl), hl
for kw in ({}, {'sectionid':[3]}, {'keys':'龍江路215'}, {'keys':'龍江路'}, {'keys':'合江街55巷'}):
    sc,st,n,hl=q(**kw)
    sample=[(e.get('houseid') or e.get('houseId'), (e.get('address') or {}).get('two') if isinstance(e.get('address'),dict) else e.get('address')) for e in hl[:4]] if hl else []
    print(kw, sc, st, 'n', n, sample)
