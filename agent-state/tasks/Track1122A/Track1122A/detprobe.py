import requests,json
UA={'User-Agent':'Mozilla/5.0 Chrome/131','Referer':'https://sale.591.com.tw/'}
for i in (21262005, 21299815):
    r=requests.get('https://bff-house.591.com.tw/v1/web/sale/detail',params={'id':i},headers=UA,timeout=25)
    print(i, r.status_code, len(r.text))
    print(r.text[:300].replace('\n',' '))
