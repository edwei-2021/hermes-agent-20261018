# 21023284（同址同價雙代銷件）存活覆核
import requests,re
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
for i in (21023284,21202966):
    r=requests.get(f'https://m.591.com.tw/v2/sale/{i}',headers=H,timeout=25)
    ok=r.status_code==200
    line=''
    if ok:
        t=r.text
        for kw in ['houseTitle']:
            m=re.search(r'"'+kw+r'":\s*"([^"]{0,60})',t)
            if m: line=m.group(1)
        m=re.search(r'"totalPrice":\s*(\d+)',t)
        if m: line+=' | 價格:'+m.group(1)
    print(i,'HTTP',r.status_code,'|',line)
