import requests, json, time, re
UA={'User-Agent':'Mozilla/5.0 Chrome/131','Referer':'https://sale.591.com.tw/'}
off=0; items=[]
while True:
    r=requests.get('https://bff-house.591.com.tw/v1/web/sale/list',params={'type':2,'category':1,'regionid':1,'section':3,'firstRow':off,'shType':'list','sort':1},headers=UA,timeout=25)
    hl=r.json().get('data',{}).get('house_list') or []
    if not hl: break
    items+=hl; off+=30
    if off>5400: break
    time.sleep(0.15)
print('collected',len(items),'last off',off)
addrs=[(e.get('houseid'), str(e.get('address'))) for e in items]
hitA=[x for x in addrs if '合江街' in x[1]]
hitB=[x for x in addrs if '龍江路' in x[1]]
print('合江街',len(hitA),hitA[:8])
print('龍江路',len(hitB),hitB[:8])
print('21262005 in list?', any(str(e.get('houseid'))=='21262005' for e in items))
