import requests,json,re
UA={'User-Agent':'Mozilla/5.0 Chrome/131','Referer':'https://sale.591.com.tw/'}
r=requests.get('https://bff-house.591.com.tw/v1/web/sale/detail',params={'id':21262005},headers=UA,timeout=25)
s=json.dumps(r.json(),ensure_ascii=False)
m=re.search(r'"([\u4e00-\u9fff][^"]{2,40})",\s*"2[2-5]\.[0-9]{4,}",\s*"12[0-1]\.[0-9]{4,}"',s)
print('addr pin:',m.group(1) if m else None)
for p in ('"price":"?(\d+)','"building_area":"?([\d.]+)','"current_floor":"?(\d+)','"total_floor":"?(\d+)'):
    mm=re.search(p,s); print(p,mm.group(1) if mm else None)
print('門牌29:', '29號' in s, ' 4樓:','"4樓' in s)
