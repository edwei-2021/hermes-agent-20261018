# 591 詳情頁存活覆核 20888791（桌面頁 + m站 API 雙來源）
import requests,re,json
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
r=requests.get('https://m.591.com.tw/v2/sale/20888791',headers=H,timeout=25)
print('m站 status:',r.status_code)
try:
    d=r.json()
    sc=d.get('data',{}).get('section',{})
    info={}
    for sec in (sc.values() if isinstance(sc,dict) else []):
        pass
    print('m站 keys:',list(d.keys()),'| result:',d.get('result'))
    t=json.dumps(d,ensure_ascii=False)
    for kw in ['saleType','status','下架','已售出']:
        for m in re.finditer(r'"'+kw+r'":\s*("[^"]*"|\d+)',t):
            print(kw,'=',m.group(1)); break
except Exception as e:
    print('m站 parse:',e,r.text[:200])
r2=requests.get('https://sale.591.com.tw/home/house/detail/2/20888791.html',headers=H,timeout=25)
print('桌面頁 status:',r2.status_code)
tx=r2.text
tt=re.search(r'<title>([^<]*)</title>',tx)
print('title:',tt.group(1).strip() if tt else None)
print('含「此物件已」?','此物件已' in tx,'| 含下架/售出? ', any(k in tx for k in ['已下架','已售出','物件不存在']))
print('含師大路135巷?','師大路135巷' in tx,'| 含1980?','1980' in tx)
