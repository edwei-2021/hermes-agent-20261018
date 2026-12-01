# Phase 2: crawl list pages + download all attachments; probe dynamic endpoints
import os,re,csv,time,requests,zipfile
from urllib.parse import urljoin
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
ATT=re.compile(r'href="([^"]*(?:dltfile|DownloadFile|www-ws[^\"]*\.(?:pdf|zip|xlsx?|docx?|kmz|kml|rar)|Content_GetFile|GetFile\.aspx)[^"]*)"',re.I)
def dl(ref,url,fname=None,tag='file'):
    d=os.path.join(POOL,ref,'files'); os.makedirs(d,exist_ok=True)
    r=get(url)
    if isinstance(r,Exception): log(ref,tag,url,'ERR','',0,'',str(r)[:90]); return None
    if r.status_code!=200: log(ref,tag,url,r.status_code,'',0,'','http'); return None
    if not fname:
        from urllib.parse import unquote, urlparse, parse_qs
        q=parse_qs(urlparse(url).query); fname=q.get('fname',['f.bin'])[0]
        fname=unquote(fname) if 'fname' in q else unquote(os.path.basename(urlparse(url).path)) or 'f.bin'
    p=os.path.join(d,re.sub(r'[\\/:*?"<>|]','_',fname)[:120])
    open(p,'wb').write(r.content); log(ref,tag,url,200,r.headers.get('content-type','')[:60],len(r.content),p)
    return p
def links_in(html,pat=None,host=None):
    out=[]
    for m in re.finditer(r'href="([^"]+)"',html):
        u=urljoin(host+'/',m.group(1)) if host and m.group(1).startswith('/') else m.group(1)
        if pat and not pat.search(u): continue
        if u.startswith('http') and u not in out: out.append(u)
    return out

# --- R06: area hub attachments (93 劃定範圍圖/公告) ---
print('R06...')
h=open(os.path.join(POOL,'R06/area_zone_hub.html'),encoding='utf-8',errors='ignore').read()
for u in links_in(h,re.compile(r'\.(pdf|zip|kmz|kml|xlsx?)',re.I)):
    dl('R06',u,tag='area_file')

# --- R05: 公辦案件列表（分頁→案件頁→附件） ---
print('R05...')
base='https://uro.gov.taipei/News.aspx?n=E610C53B71AA15CA&sms=28D96A39D4881924'
case_urls=[]; page=1
while page<=40:
    u=base+(f'&page={page}' if page>1 else '')
    r=get(u)
    if isinstance(r,Exception) or r.status_code!=200: break
    html=r.text; found=links_in(html,re.compile(r'News_Content\.aspx\?'), 'https://uro.gov.taipei')
    new=[x for x in found if x not in case_urls]
    if not new and page>1: break
    case_urls+=new; page+=1; time.sleep(0.4)
print('  cases:',len(case_urls))
for i,cu in enumerate(case_urls):
    r=get(cu)
    if isinstance(r,Exception) or r.status_code!=200: log('R05','case',cu,'ERR','','',str(r)[:80]); continue
    sid=re.search(r's=([0-9A-Fa-f]+)',cu); nm=sid.group(1)[:12] if sid else str(i)
    p=os.path.join(POOL,'R05/cases'); os.makedirs(p,exist_ok=True)
    fp=os.path.join(p,f'case_{nm}.html'); open(fp,'wb').write(r.content)
    log('R05','case',cu,200,'text/html',len(r.content),fp)
    for au in links_in(r.text,re.compile(r'\.(pdf|zip|kmz|kml|docx?|xlsx?)',re.I)):
        dl('R05',au,tag='case_file')
    time.sleep(0.3)

# --- R04: 審議會議程及紀錄（同 uro.gov 網，抓頁面連結＋附件） ---
print('R04...')
h4=open(os.path.join(POOL,'R04/agenda_list.html'),encoding='utf-8',errors='ignore').read()
seen=set()
for u in links_in(h4,re.compile(r'(News_Content|cp\.aspx|dltfile)',re.I),'https://uro.gov.taipei'):
    if u in seen: continue
    seen.add(u)
    if 'dltfile' in u.lower(): dl('R04',u,tag='att')
    else:
        r=get(u)
        if isinstance(r,Exception) or r.status_code!=200: continue
        fn='pg_'+re.sub(r'\W','',u)[-14:]+'.html'
        p=os.path.join(POOL,'R04/pages'); os.makedirs(p,exist_ok=True)
        open(os.path.join(p,fn),'wb').write(r.content); log('R04','page',u,200,'text/html',len(r.content),p+'/'+fn)
        for au in links_in(r.text,re.compile(r'\.(pdf|zip|docx?)',re.I)): dl('R04',au,tag='att')
        time.sleep(0.3)

# --- R12: 海砂屋/紅黃單 全PDF ---
print('R12...')
h12=open(os.path.join(POOL,'R12/hazard_list_page.html'),encoding='utf-8',errors='ignore').read()
pdfs=[u for u in links_in(h12,re.compile(r'\.pdf',re.I)) if 'Upload' in u]
print('  pdfs:',len(pdfs))
for u in pdfs: dl('R12',u,tag='hazard_pdf')

# --- R18: 都更法規列表＋附件 ---
print('R18...')
base18='https://uro.gov.taipei/News.aspx?n=F511910B5A36351D&sms=234E13F5FE7D88EA'
page=1; urls18=[]
while page<=15:
    u=base18+(f'&page={page}' if page>1 else '')
    r=get(u)
    if isinstance(r,Exception) or r.status_code!=200: break
    found=[x for x in links_in(r.text,re.compile(r'News_Content\.aspx\?'),'https://uro.gov.taipei') if x not in urls18]
    if not found and page>1: break
    urls18+=found; page+=1; time.sleep(0.3)
print('  law pages:',len(urls18))
for u in urls18:
    r=get(u)
    if isinstance(r,Exception) or r.status_code!=200: continue
    sid=re.search(r's=([0-9A-Fa-f]+)',u)
    p=os.path.join(POOL,'R18/pages'); os.makedirs(p,exist_ok=True)
    fp=os.path.join(p,'law_'+(sid.group(1)[:12] if sid else 'x')+'.html'); open(fp,'wb').write(r.content)
    log('R18','law',u,200,'text/html',len(r.content),fp)
    for au in links_in(r.text,re.compile(r'\.(pdf|zip|docx?|odt)',re.I)): dl('R18',au,tag='law_file')
    time.sleep(0.25)

# --- R20: 7599 書表附件 ---
print('R20...')
for ref,tag in [('R20','p7599_forms'),('R19','ua_faq'),('R21','p7599_faq'),('R22','p575_faq'),('R11','permit_entry'),('R30','ppp_home')]:
    h=open(os.path.join(POOL,ref,f'{tag}.html'),encoding='utf-8',errors='ignore').read()
    for u in links_in(h,re.compile(r'\.(pdf|zip|xlsx?|docx?|kmz|kml)',re.I)):
        dl(ref,u,tag='att')

# --- R07/R08/R09/R10 endpoint 探測（記錄不下載圖資） ---
print('endpoints...')
for ref,tag in [('R07','udd_planmap'),('R08','urban_renewal_estimator'),('R09','zone_lookup'),('R10','land_cloud')]:
    h=open(os.path.join(POOL,ref,f'{tag}.html'),encoding='utf-8',errors='ignore').read()
    eps=sorted(set(re.findall(r'https?://[^"\'\s<>)]+(?:WMTS|WMS|WFS|arcgis|arcgis/rest|api\.|/api/|FeatureServer|MapServer)[^"\'\s<>)]*',h,re.I)))
    open(os.path.join(POOL,ref,'endpoints.txt'),'w').write('\n'.join(eps))
    log(ref,'endpoints',tag,'',' ',len(eps),os.path.join(POOL,ref,'endpoints.txt'))

# --- R02/R03: ASP.NET postback 尝试全量列表 ---
print('R02/R03 probe...')
for ref,pg in [('R02','r_progress.aspx'),('R03','ua_frmEasyQuery.aspx')]:
    u=f'https://gis.uro.taipei/{pg}'
    s=requests.Session(); s.headers.update(H)
    try:
        g=s.get(u,timeout=45,verify=False); html=g.text
        vs=re.search(r'id="__VIEWSTATE" value="([^"]+)"',html)
        gv=re.search(r'id="__VIEWSTATEGENERATOR" value="([^"]+)"',html)
        ev=re.search(r'id="__EVENTVALIDATION" value="([^"]+)"',html)
        if vs:
            data={'__VIEWSTATE':vs.group(1),'__VIEWSTATEGENERATOR':gv.group(1) if gv else '','__EVENTVALIDATION':ev.group(1) if ev else '','__EVENTTARGET':'','__EVENTARGUMENT':''}
            r2=s.post(u,data=data,timeout=60,verify=False)
            p=os.path.join(POOL,ref,'postback_all.html'); open(p,'wb').write(r2.content)
            log(ref,'postback',u,r2.status_code,'text/html',len(r2.content),p)
            print(' ',ref,'postback',r2.status_code,len(r2.content))
    except Exception as e: log(ref,'postback',u,'ERR','','',str(e)[:90])

# --- R24: data.taipei 備援 API 端點 ---
print('R24...')
for alt in ['https://data.taipei/api/v2/dataset?qs=%E9%83%BD%E6%9B%B4%E6%96%B0&limit=50',
            'https://data.taipei/api/dataset?keyword=%E9%83%BD%E6%9B%B4&limit=50',
            'https://data.taipei/opendata/datalist/apiAccess?busiId=11010']:
    r=get(alt)
    st='ERR' if isinstance(r,Exception) else r.status_code
    p=os.path.join(POOL,'R24',re.sub(r'\W','',alt)[-30:]+'.json')
    if not isinstance(r,Exception) and r.status_code==200:
        open(p,'wb').write(r.content); log('R24','api_alt',alt,200,r.headers.get('content-type','')[:60],len(r.content),p)
    else: log('R24','api_alt',alt,str(st),'',0,'')

# --- R15: 指向 lvr-cache 正典 + 列出台北市檔 ---
print('R15...')
zd='/mnt/d/h-data/lvr-cache/season'
out=[]
if os.path.isdir(zd):
    for z in sorted(os.listdir(zd)):
        if z.endswith('.zip'):
            try:
                with zipfile.ZipFile(os.path.join(zd,z)) as zf:
                    tp=[n for n in zf.namelist() if re.match(r'^\d+[A-Za-z]?\d?a[^/]*\.csv$',n)]
                    out.append(z+' -> '+','.join(tp))
            except Exception as e: out.append(z+' ERR '+str(e)[:50])
open(os.path.join(POOL,'R15','lvr_zip_contents.txt'),'w',encoding='utf-8').write('\n'.join(out))
log('R15','zip_pointer','/mnt/d/h-data/lvr-cache/season','200','dir',len(out),os.path.join(POOL,'R15','lvr_zip_contents.txt'))
print('P2 DONE')
