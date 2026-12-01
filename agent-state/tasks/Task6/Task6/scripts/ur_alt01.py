# ALT: 內政部國土署都更入口網（twur.nlma.gov.tw）核定案件全量入庫
import os,re,time,csv,requests
from urllib.parse import urljoin
POOL='/mnt/d/h-data/ur-pool'; ALT=os.path.join(POOL,'ALT01_國土署核定案件')
H={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36'}
requests.packages.urllib3.disable_warnings()
def log(*a):
    with open(os.path.join(POOL,'manifest.csv'),'a',newline='',encoding='utf-8') as f: csv.writer(f).writerow(list(a))
def get(u,t=2):
    for i in range(t):
        try: return requests.get(u,headers=H,timeout=60,verify=False)
        except Exception as e:
            if i==t-1: return e
            time.sleep(2)
SECTIONS={'rebuild':'核定重建案件(117頁)','renovate':'核定整建維護案件(16頁)'}
for key,label in SECTIONS.items():
    r=get(f'https://twur.nlma.gov.tw/zh/urban/{key}/0')
    if isinstance(r,Exception) or r.status_code!=200:
        log('ALT01','section',key,'ERR','','',str(r)[:80]); print(key,'ERR'); continue
    total=1
    pages_found=[int(x) for x in re.findall(r'page=(\d+)',r.text)]
    if pages_found: total=max(pages_found)
    d=os.path.join(ALT,key); os.makedirs(d,exist_ok=True)
    saved=0; rows=0
    for p in range(1,total+1):
        u=f'https://twur.nlma.gov.tw/zh/urban/{key}/0?page={p}'
        rr=get(u)
        if isinstance(rr,Exception) or rr.status_code!=200: break
        txt=rr.text
        # 抓表格列數確認有内容
        n=len(re.findall(r'<tr[^>]*>\s*<td',txt))
        if n==0 and p>1: break
        fp=os.path.join(d,f'{key}_p{p:03d}.html')
        open(fp,'wb').write(rr.content); saved+=1; rows+=n
        log('ALT01','page',u,200,'text/html',len(rr.content),fp)
        time.sleep(0.25)
    print(f'{label}: {saved}頁 {rows}列')
print('ALT DONE')
