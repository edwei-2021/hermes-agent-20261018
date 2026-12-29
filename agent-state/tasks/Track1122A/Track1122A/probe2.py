import requests, re
UA={'User-Agent':'Mozilla/5.0 Chrome/131','Referer':'https://sale.591.com.tw/'}
urls=[
 'https://sale.591.com.tw/list?region=1&section=3&keys=%E5%90%88%E6%B1%9F%E8%A1%9755%E5%B7%B7',
 'https://sale.591.com.tw/home/search_result?region=1&keys=%E9%BE%8D%E6%B1%9F%E8%B7%AF215',
 'https://bff-house.591.com.tw/v1/web/sale/list?type=2&category=1&regionid=1&keys=%E9%BE%8D%E6%B1%9F%E8%B7%AF215&firstRow=0&shType=list&sort=1',
 'https://sale.591.com.tw/map/list?region=1&keys=%E9%BE%8D%E6%B1%9F%E8%B7%AF215',
]
for u in urls:
    try:
        r=requests.get(u,headers=UA,timeout=25)
        ids=re.findall(r'data-id="(\d{6,8})"',r.text) or re.findall(r'"houseId":(\d{6,8})',r.text)
        print(r.status_code,len(r.text),u[:70],'ids',len(set(ids)),list(dict.fromkeys(ids))[:8])
    except Exception as e: print('ERR',u[:60],str(e)[:50])
