# 共同任務1110A 核心管線：176標的 → 地段號 + 更新地區圈選 + 國土署核定案比對
import json,re,time,os,requests
requests.packages.urllib3.disable_warnings()
H={'User-Agent':'Mozilla/5.0 Chrome/124'}
B='https://www.historygis.udd.gov.taipei/arcgis/rest/services'
D='/home/kevin/Task5/data/t5a1120/'
def J(u,p=None,t=3):
    for i in range(t):
        try:
            r=requests.get(u,headers=H,timeout=30,verify=False,params=p)
            return r.json()
        except Exception:
            time.sleep(2)
    return None
# --- targets
main=json.load(open('/home/kevin/Task5/data/t5a1120/main.json',encoding='utf-8'))
ver=json.load(open('/home/kevin/Task5/data/t5a1120/verify.json',encoding='utf-8'))
targets=[]
for src,grp in ((main,'main'),(ver,'verify')):
    for it in src:
        ll=it.get('latlng')
        if isinstance(ll,str): ll=json.loads(ll)
        targets.append({'id':it['id'],'grp':grp,'district':it.get('district'),'addr':it.get('addr'),
                        'name':it.get('name'),'price':it.get('price'),'age':it.get('age'),
                        'floor':it.get('floor'),'qz':it.get('qz'),'td':it.get('td'),
                        'lat':ll[0] if ll else None,'lng':ll[1] if ll else None,
                        'url':it.get('url','')})
az=json.load(open('/home/kevin/Task5/data/t5a1120/auc34_zone.json',encoding='utf-8'))
lat=lng=None
for it in (az if isinstance(az,list) else az.get('items',[])):
    if '新生南路一段140巷' in str(it):
        s=str(it)
        m=re.search(r'(25\.\d+)[,\s]+(121\.\d+)',s)
        if m: lat,lng=float(m.group(1)),float(m.group(2))
        break
targets.append({'id':'AUC21088776','grp':'auction','district':'大安區','addr':'台北市大安區新生南路一段140巷9號',
                'name':'法拍進行中','price':2448,'age':None,'floor':None,'qz':None,'td':None,
                'lat':lat,'lng':lng,'url':''})
print('auction coords:',lat,lng)
print('targets:',len(targets))
# --- 地段號 point query (cache)
cache={}
cf=D+'sects.json'
if os.path.exists(cf): cache=json.load(open(cf,encoding='utf-8'))
for t in targets:
    if t['id'] in cache or not t['lat']: continue
    got=None
    for lid in (3,2,1,0):
        d=J(f'{B}/Urban/Land/MapServer/{lid}/query',
            {'where':'1=1','geometry':f"{t['lng']},{t['lat']}",'geometryType':'esriGeometryPoint',
             'inSR':'4326','spatialRel':'esriSpatialRelIntersects','outFields':'SECT1,SECT2,TOWN','f':'json','outSR':'4326'})
        fs=(d or {}).get('features',[])
        if fs:
            a=fs[0]['attributes']; got=f"{a.get('TOWN','')}|{a.get('SECT1','')}|{a.get('SECT2','')}"
            break
        time.sleep(0.3)
    cache[t['id']]=got; time.sleep(1.0)
    print('sect',t['id'],got,flush=True)
json.dump(cache,open(cf,'w',encoding='utf-8'),ensure_ascii=False)
# --- 更新地區 containment
feats=json.load(open(D+'ua_polygons.json',encoding='utf-8'))
def pip(pt,poly):
    x,y=pt; inside=False
    for ring in poly:
        j=len(ring)-1
        for i in range(len(ring)):
            xi,yi=ring[i]; xj,yj=ring[j]
            if (yi>y)!=(yj>y) and x<(xj-xi)*(y-yi)/(yj-yi)+xi: inside=not inside
            j=i
    return inside
def rings(g):
    if not g: return []
    if 'rings' in g: return g['rings']
    if 'paths' in g: return [p for p in g['paths']]
    return []
polys=[]
for f in feats:
    rs=[r for r in rings(f['geometry']) if len(r)>=3]
    if rs: polys.append((f['attributes'],rs))
print(' polygons with rings:',len(polys))
for t in targets:
    hits=[]
    if t['lat']:
        for a,rs in polys:
            if pip((t['lng'],t['lat']),rs):
                pd=a.get('PLANDATE')
                hits.append({'PROJNUM':a.get('PROJNUM'),'PLANDES':a.get('PLANDES'),
                             'PLANDATE':pd,'PLANLEV':a.get('PLANLEV')})
    t['ua_hits']=hits
# --- ALT01 核定案件
cases=[]
for sub in ('rebuild','renovate'):
    import glob as g
    for fp in g.glob(f'/mnt/d/h-data/ur-pool/ALT01_國土署核定案件/{sub}/*.html'):
        h=open(fp,encoding='utf-8',errors='ignore').read()
        for row in re.findall(r'<tr[^>]*>(.*?)</tr>',h,re.S):
            cells=[re.sub(r'\s+',' ',re.sub(r'<[^>]+>','',c)).strip() for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>',row,re.S)]
            if len(cells)>=4 and cells[0] in ('臺北市','台北市'):
                cases.append({'yr':cells[1],'name':cells[2],'agent':cells[3],'type':sub})
print('ALT01 北市核定案:',len(cases))
secre=re.compile(r'([\u4e00-\u9fa5]{2,4}段)(?:([\u4e00-\u9fa5一二三四五六七八九十]小段))?')
for t in targets:
    sc=cache.get(t['id']) or ''
    parts=sc.split('|') if sc else []
    sect=(parts[1] if len(parts)>1 else '')+(parts[2] if len(parts)>2 else '')
    t['sect']=sect
    hits=[]
    if sect:
        s1=re.match(r'([\u4e00-\u9fa5]{2,4}段)',sect)
        for c in cases:
            m=secre.search(c['name'])
            if not m: continue
            csect=(m.group(1)+(m.group(2) or ''))
            if sect==csect:
                hits.append(c)
            elif s1 and csect.startswith(s1.group(1)) and len(sect)>len(s1.group(1)):
                hits.append({**c,'_partial':s1.group(1)+'段級'})
    t['case_hits']=hits
json.dump(targets,open(D+'1110a1120_core.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
ua=sum(1 for t in targets if t['ua_hits']); ch=sum(1 for t in targets if t['case_hits'])
print(f'完成: {len(targets)}件 | 更新地區內: {ua} | 核定案段號命中: {ch} → data/1110a1120_core.json')
