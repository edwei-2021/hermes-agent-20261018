# Phase 3: fix R05/R18 relative-link crawl; R02/R03 ashx data endpoints; R07 case-file API; geoserver/arcgis capabilities; R24 CKAN probe
import os,re,csv,time,requests
from urllib.parse import urljoin, urlparse, parse_qs, unquote
POOL='/mnt/d/h-data/ur-pool'
H={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'}
requests.packages.urllib3.disable_warnings()
MAN=os.path.join(POOL,'manifest.csv')
def log(ref,tag,url,st,ct,by,path,err=''):
    with open(MAN,'a',newline='',encoding='utf-8') as f: csv.writer(f).writerow([ref,tag,url,st,ct,by,path,err])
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
def dl(ref,url,tag='file'):
    r=get(url)
    if isinstance(r,Exception) or r.status_code!=200: log(ref,tag,url,'ERR' if isinstance(r,Exception) else r.status_code,'',0,'','dl_fail'); return None
    q=parse_qs(urlparse(url).query)
    fn=q.get('filename',q.get('fname',[None]))[0]
    fn=unquote(fn) if fn else (unquote(os.path.basename(urlparse(url).path)) or 'f.bin')
    d=os.path.join(POOL,ref,'files'); os.makedirs(d,exist_ok=True)
    p=os.path.join(d,re.sub(r'[\\/:*?"<>|]','_',fn)[:150])
    if os.path.exists(p): return p
    open(p,'wb').write(r.content); log(ref,tag,url,200,r.headers.get('content-type','')[:60],len(r.content),p)
    return p

# --- R05 公辦案件：正確相对URL爬全列表+分頁+附件 ---
print('R05 fix...')
base='https://uro.gov.taipei/News.aspx?n=E610C53B71AA15CA&sms=28D96A39D4881924'
cases=[]; page=1
while page<=60:
    u=base+(f'&page={page}' if page>1 else '')
    r=get(u)
    if isinstance(r,Exception) or r.status_code!=200: break
    found=[x for x in hrefs(r.text,u) if 'News_Content.aspx' in x and 'n=E610C53B71AA15CA' in x]
    new=[x for x in found if x not in cases]
    if not new: break
    cases+=new; page+=1; time.sleep(0.35)
print('  cases:',len(cases))
for cu in cases:
    r=get(cu)
    if isinstance(r,Exception) or r.status_code!=200: continue
    sid=re.search(r's=([0-9A-Fa-f]+)',cu); nm=sid.group(1)[:12] if sid else 'x'
    p=os.path.join(POOL,'R05/cases'); os.makedirs(p,exist_ok=True)
    fp=os.path.join(p,f'case_{nm}.html'); open(fp,'wb').write(r.content)
    log('R05','case',cu,200,'text/html',len(r.content),fp)
    for au in hrefs(r.text,cu):
        if ATT.search(au): dl('R05',au,'case_file')
    time.sleep(0.25)

# --- R18 法規：同法 ---
print('R18 fix...')
base18='https://uro.gov.taipei/News.aspx?n=F511910B5A36351D&sms=234E13F5FE7D88EA'
laws=[]; page=1
while page<=20:
    u=base18+(f'&page={page}' if page>1 else '')
    r=get(u)
    if isinstance(r,Exception) or r.status_code!=200: break
    found=[x for x in hrefs(r.text,u) if 'News_Content.aspx' in x and 'n=F511910B5A36351D' in x]
    new=[x for x in found if x not in laws]
    if not new: break
    laws+=new; page+=1; time.sleep(0.3)
print('  laws:',len(laws))
for lu in laws:
    r=get(lu)
    if isinstance(r,Exception) or r.status_code!=200: continue
    sid=re.search(r's=([0-9A-Fa-f]+)',lu)
    p=os.path.join(POOL,'R18/pages'); os.makedirs(p,exist_ok=True)
    fp=os.path.join(p,'law_'+(sid.group(1)[:12] if sid else 'x')+'.html'); open(fp,'wb').write(r.content)
    log('R18','law',lu,200,'text/html',len(r.content),fp)
    for au in hrefs(r.text,lu):
        if ATT.search(au): dl('R18',au,'law_file')
    time.sleep(0.2)

# --- R02/R03 ashx 端點探測 ---
print('R02/R03 ashx...')
for ref,pg in [('R02','r_progress.aspx'),('R03','ua_frmEasyQuery.aspx')]:
    html=open(os.path.join(POOL,ref,'progress_form.html' if ref=='R02' else 'ua_frm_query.html'),encoding='utf-8',errors='ignore').read()
    eps=sorted(set(re.findall(r'["\']([a-zA-Z0-9_/.-]+\.(?:ashx|asmx))["\'][^>]{0,80}',html)))
    raw=sorted(set(re.findall(r'(?:url|src|action)\s*[:=]\s*["\']([^"\']*(?:ashx|asmx)[^"\']*)',html,re.I)))
    open(os.path.join(POOL,ref,'endpoints.txt'),'w').write('\n'.join(eps+raw))
    for e in raw[:6]:
        u=urljoin(f'https://gis.uro.taipei/{pg}',e)
        r=get(u)
        st='ERR' if isinstance(r,Exception) else r.status_code
        if not isinstance(r,Exception) and r.status_code==200 and len(r.content)>200:
            p=os.path.join(POOL,ref,'ep_'+re.sub(r'\W','',u)[-24:]+'.txt'); open(p,'wb').write(r.content)
            log(ref,'ashx_get',u,200,'',len(r.content),p)
        else: log(ref,'ashx_get',u,str(st),'',0,'','probe')

# --- R07: 都審報告書檔案 API 探測（caseid 樣本 11103000122） ---
print('R07 api...')
for probe in ['https://gis.udd.gov.taipei/UddDelibNewCogReport/api/UploadFile?caseid=11103000122&kind=R1&filename=x',
              'https://gis.udd.gov.taipei/UddDelibNewCogReport/api/Case',
              'https://gis.udd.gov.taipei/UddDelibNewCogReport/api/UploadFile/list?caseid=11103000122']:
    r=get(probe,tries=1)
    st='ERR' if isinstance(r,Exception) else r.status_code
    log('R07','api_probe',probe,str(st),'',0 if isinstance(r,Exception) else len(r.content),'')
# geoserver WMS capabilities（分區/更新地區圖層）
g='http://www.zonemap.taipei.gov.tw:8080/geoserver/wms?service=WMS&version=1.3.0&request=GetCapabilities'
r=get(g)
if not isinstance(r,Exception) and r.status_code==200:
    p=os.path.join(POOL,'R09','geoserver_wms_capabilities.xml'); open(p,'wb').write(r.content)
    log('R09','geoserver',g,200,'xml',len(r.content),p); print('  geoserver caps:',len(r.content))
else: log('R09','geoserver',g,'ERR','',0,'','geoserver_fail')

# --- R08: arcgiserv MapServer 目錄 ---
print('R08 arcgis...')
for ms in ['https://arcgiserv.gov.taipei/server/rest/services?f=json',
           'https://arcgiserv.gov.taipei/server/rest/services/TAIPEI_MAP/MapServer?f=json']:
    r=get(ms)
    if not isinstance(r,Exception) and r.status_code==200:
        p=os.path.join(POOL,'R08','arc_'+re.sub(r'\W','',ms)[-20:]+'.json'); open(p,'wb').write(r.content)
        log('R08','arcgis',ms,200,'json',len(r.content),p); print('  ',ms[-30:],len(r.content))
    else: log('R08','arcgis',ms,'ERR','','', '','arc_fail')

# --- R24: data.taipei CKAN/新API探測 ---
print('R24...')
for probe in ['https://data.taipei/api/v1/dataset?qs=%E9%83%BD%E6%9B%B4&limit=10',
              'https://data.taipei/opendata/datalist/apiAccess?qs=%E9%83%BD%E5%B8%82%E6%9B%B4%E6%96%B0',
              'https://data.taipei/api/v2/dataset/search?keyword=%E9%83%BD%E6%9B%B4',
              'https://data.taipei/dataset/api/v1/dataset?qs=%E9%83%BD%E6%9B%B4']:
    r=get(probe,tries=1)
    st='ERR' if isinstance(r,Exception) else r.status_code
    if not isinstance(r,Exception) and r.status_code==200 and len(r.content)>100:
        p=os.path.join(POOL,'R24','api_'+re.sub(r'\W','',probe)[-16:]+'.json'); open(p,'wb').write(r.content)
        log('R24','api_try',probe,200,r.headers.get('content-type','')[:40],len(r.content),p); print('  OK',probe[:60],len(r.content))
    else:
        log('R24','api_try',probe,str(st),'',0,'','fail')
print('P3 DONE')
