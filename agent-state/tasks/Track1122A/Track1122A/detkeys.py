import requests,json
UA={'User-Agent':'Mozilla/5.0 Chrome/131','Referer':'https://sale.591.com.tw/'}
r=requests.get('https://bff-house.591.com.tw/v1/web/sale/detail',params={'id':21262005},headers=UA,timeout=25)
j=r.json()
w=j.get('ware',{})
fl={k:v for k,v in w.items() if 'floor' in k.lower() or '樓' in str(v)}
print('floor-ish:',fl)
print('addr-ish:',{k:v for k,v in w.items() if 'addr' in k.lower() or 'street' in k.lower() or 'lane' in k.lower() or 'village' in k.lower()})
pin=[k for k in w if 'lat' in k.lower() or 'lng' in k.lower() or 'lon' in k.lower()]
print('pin keys:',{k:w[k] for k in pin})
