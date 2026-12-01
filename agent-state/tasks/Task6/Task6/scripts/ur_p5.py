# P5: finish R18 remaining 17 law pages + attachments; check R05 case attachments pattern
import os,re,csv,time,requests
from urllib.parse import urljoin, urlparse, parse_qs, unquote
POOL='/mnt/d/h-data/ur-pool'
H={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) Chrome/124'}
import urllib3; urllib3.disable_warnings()
MAN=os.path.join(POOL,'manifest.csv')
def log(*a):
    with open(MAN,'a',newline='',encoding='utf-8') as f: csv.writer(f).writerow(list(a))
def get(u):
    try: return requests.get(u,headers=H,timeout=60,verify=False)
    except Exception as e: return e
def sid_of(u): return (parse_qs(urlparse(u).query).get('s',['x'])[0])[:14]
ATT=re.compile(r'\.(pdf|zip|kmz|kml|docx?|xlsx?|odt)',re.I)
def hrefs(html,base):
    out=[]
    for m in re.finditer(r'href="([^"]+)"',html):
        u=urljoin(base,m.group(1))
        if u.startswith('http') and u not in out: out.append(u)
    return out
urls=[l.strip() for l in open('/tmp/r18_urls.txt') if l.strip()]
have={f[:-5] for f in os.listdir(os.path.join(POOL,'R18/pages')) if f.endswith('.html')}
done=0; skip=0
for u in urls:
    key='law_'+sid_of(u)
    if key in have: skip+=1; continue
    r=get(u)
    if isinstance(r,Exception) or r.status_code!=200: log('R18','pg5',u,'ERR','','',str(r)[:60]); continue
    p=os.path.join(POOL,'R18/pages'); os.makedirs(p,exist_ok=True)
    fp=os.path.join(p,key+'.html'); open(fp,'wb').write(r.content)
    log('R18','pg5',u,200,'text/html',len(r.content),fp); done+=1
    for au in hrefs(r.text,u):
        if ATT.search(au):
            rr=get(au)
            if not isinstance(rr,Exception) and rr.status_code==200:
                fn=(parse_qs(urlparse(au).query).get('filename',parse_qs(urlparse(au).query).get('fname',[None]))[0])
                fn=unquote(fn) if fn else (unquote(os.path.basename(urlparse(au).path)) or 'f.bin')
                d=os.path.join(POOL,'R18','files'); os.makedirs(d,exist_ok=True)
                pp=os.path.join(d,re.sub(r'[\\/:*?"<>|]','_',fn)[:150])
                if not os.path.exists(pp): open(pp,'wb').write(rr.content)
                log('R18','file5',au,200,'',len(rr.content),pp)
    time.sleep(0.25)
print('R18 done:',done,'skip:',skip,'total now:',len(os.listdir(os.path.join(POOL,'R18/pages'))))
# R05 附件樣式檢查
sample=os.path.join(POOL,'R05/cases',sorted(os.listdir(os.path.join(POOL,'R05/cases')))[0])
h=open(sample,encoding='utf-8',errors='ignore').read()
print('sample att-like:',[x for x in hrefs(h,'https://uro.gov.taipei/') if ATT.search(x)][:5])
print('P5 DONE')
