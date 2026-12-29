# 測 591 關鍵字搜尋 SSR 是否可用、能抽 data-id
import requests, re
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36'}
for kw in ('合江街55巷29','龍江路215','合江街55巷','龍江路215巷'):
    for base in ('https://sale.591.com.tw/search/list?region=1&keyword=',):
        r=requests.get(base+kw,headers=UA,timeout=25)
        ids=re.findall(r'data-id="(\d{6,8})"',r.text)
        print(kw,r.status_code,len(r.text),'ids',len(set(ids)),list(dict.fromkeys(ids))[:12])
