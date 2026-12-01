# P4: fix R05/R18 filename collision (parse s= properly), download case/law pages + attachments; geoserver/R24 retries
import os,re,csv,time,requests
from urllib.parse import urljoin, urlparse, parse_qs, unquote
POOL='/mnt/d/h-data/ur-pool'
H={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'}
requests.packages.urllib3.disable_warnings()
MAN=os.path.join(POOL,'manifest.csv')
def log(*a):
    with open(MAN,'a',newline='',encoding='utf-8') as f: csv.writer(f).writerow(list(a))
def get(u,tries=2):
    for i in range(tries):
        try: return requests.get(u,headers=H,timeout=60,verify=False)
        except Exception as e:
            if i==tries-1: return e
            time.sleep(2)
def hrefs(html,base):
    out=[]
    for m in re.finditer(r'href="([^"]+)"',html):
        u=urljoin(base,m.group(1))
        if u.startswith('http') and u not in out: out.append(u)
    return out
ATT=re.compile(r'\.(pdf|zip|kmz|kml|docx?|xlsx?|odt)',re.I)
def sid_of(u):
    q=parse_qs(urlparse(u).query)
    return (q.get('s',['x'])[0])[:14]
def dl(ref,url,tag):
    r=get(url)
    if isinstance(r,Exception) or r.status_code!=200: log(ref,tag,url,'ERR' if isinstance(r,Exception) else r.status_code,'',0,'','dl'); return
    q=parse_qs(urlparse(url).query)
    fn=(q.get('filename',q.get('fname',[None]))[0]) if ('filename' in q or 'fname' in q) else (unquote(os.path.basename(urlparse(url).path)) or 'f.bin')
    d=os.path.join(POOL,ref,'files'); os.makedirs(d,exist_ok=True)
    p=os.path.join(d,re.sub(r'[\\/:*?"<>|]','_',fn)[:150])
    if os.path.exists(p): return
    open(p,'wb').write(r.content); log(ref,tag,url,200,r.headers.get('content-type','')[:60],len(r.content),p)

def crawl(ref,base,marker,maxpage=1):
    items=[]
    for page in range(1,maxpage+1):
        u=base+(f'&page={page}' if page>1 else '')
        r=get(u)
        if isinstance(r,Exception) or r.status_code!=200: break
        found=[x for x in hrefs(r.text,u) if 'News_Content.aspx' in x and f'n={marker}' in x]
        new=[x for x in found if x not in items]
        if not new: break
        items+=new; time.sleep(0.3)
    print(ref,'items:',len(items))
    for iu in items:
        r=get(iu)
        if isinstance(r,Exception) or r.status_code!=200: log(ref,'pg',iu,'ERR','','',str(r)[:60]); continue
        p=os.path.join(POOL,ref,'cases' if ref=='R05' else 'pages'); os.makedirs(p,exist_ok=True)
        fp=os.path.join(p,(ref+'_' if ref=='R05' else 'law_')+sid_of(iu)+'.html')
        open(fp,'wb').write(r.content); log(ref,'pg',iu,200,'text/html',len(r.content),fp)
        for au in hrefs(r.text,iu):
            if ATT.search(au): dl(ref,au,'file')
        time.sleep(0.25)

crawl('R05','https://uro.gov.taipei/News.aspx?n=E610C53B71AA15CA&sms=28D96A39D4881924','E610C53B71AA15CA')
crawl('R18','https://uro.gov.taipei/News.aspx?n=F511910B5A36351D&sms=234E13F5FE7D88EA','F511910B5A36351D')

# geoserver 備援
for g in ['https://zonemap.taipei.gov.tw/geoserver/wms?service=WMS&version=1.3.0&request=GetCapabilities',
          'https://www.zonemap.taipei.gov.tw/geoserver/wms?service=WMS&request=GetCapabilities']:
    r=get(g,tries=1)
    if not isinstance(r,Exception) and r.status_code==200 and len(r.content)>2000:
        p=os.path.join(POOL,'R09','geoserver_wms_capabilities.xml'); open(p,'wb').write(r.content)
        log('R09','geoserver2',g,200,'xml',len(r.content),p); print('geoserver OK',len(r.content)); break
    else: log('R09','geoserver2',g,'ERR' if isinstance(r,Exception) else r.status_code,'',0,'','unreach')

# R24 最後嘗試（不同 UA/headers）
for u in ['https://data.taipei/api/v1/dataset?qs=%E9%83%BD%E5%B8%82%E6%9B%B4%E6%96%B0&limit=20']:
    try:
        r=requests.get(u,headers={'accept':'application/json'},timeout=30,verify=False)
        log('R24','api_final',u,r.status_code,r.headers.get('content-type','')[:40],len(r.content),'' if r.status_code!=200 else u)
        if r.status_code==200:
            p=os.path.join(POOL,'R24','dataset_search.json'); open(p,'wb').write(r.content); print('R24 OK',len(r.content))
    except Exception as e: log('R24','api_final',u,'ERR','','',str(e)[:60])
print('P4 DONE')
