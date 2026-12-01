#!/usr/bin/env python3
# 租賃參考：實價租賃成交(整層+分租) + 5km內591招租量 + 租賃熱度 → rent_refs.json
import json, math, pickle, re

TG=json.load(open('/home/kevin/.hermes/cache/scratch/ks_geo_v2.json'))
H=TG['H']; L=TG['L']
POOL=json.load(open('/home/kevin/.hermes/cache/scratch/rent_pool.json'))
RG=json.load(open('/home/kevin/.hermes/cache/scratch/rent_road_geo.json'))
RENT=pickle.load(open('/home/kevin/.hermes/cache/lvr/lvr_rent_ks.pkl','rb'))
CUT12='2025-10-29'; CUT24='2024-10-29'

def hav(a,b):
    p=math.pi/180
    x=math.sin((b[0]-a[0])*p/2)**2+math.cos(a[0]*p)*math.cos(b[0]*p)*math.sin((b[1]-a[1])*p/2)**2
    return 2*6371*math.asin(math.sqrt(x))

def cat(t):
    if '公寓' in t: return {'公寓'}
    if '透天' in t: return {'透天厝'}
    return {'住宅大樓','華廈','商業大樓','辦公商業大樓','店鋪','店面','其他'}

def suite_label(rtype,k):
    b='大樓' if rtype in ('住宅大樓','華廈','商業大樓','辦公商業大樓') else ('公寓' if rtype=='公寓' else ('透天' if '透天' in rtype else '其他'))
    z='雅房' if '雅房' in k else '套房'
    return f'{b}{z}'

def roadkey(road):
    return re.sub(r'[0-9０-９].*$','',road or '')

def rent_rows(t, whole=True):
    road=roadkey(t.get('road') or '')
    cats=cat(t.get('type') or '')
    out=[]
    for r in RENT:
        if r['dist']!=t['dist']: continue
        if whole:
            if r['kind'] not in ('整棟(戶)出租','分層出租',''): continue
            if not road or not r.get('road') or road not in r['road'] and r['road'] not in road: continue
            if not (t['ping']*0.6<=r['ping']<=t['ping']*1.4): continue
            if r['type'] and r['type'] not in cats: continue
        else:
            if r['kind'] not in ('獨立套房','分租套房','分租雅房'): continue
            if not road or not r.get('road') or (road not in r['road'] and r['road'] not in road): continue
        out.append(r)
    out.sort(key=lambda r:r['date'],reverse=True)
    return out

def supply(pt,km=5.0):
    n=0; zh=0; taof=0; ya=0
    for dist,d in POOL.items():
        for cid,c in d.items():
            g=RG.get(dist+'|'+c.get('road',''))
            if not g: continue
            if hav(pt,g)>km: continue
            n+=1
            t=c.get('lay','')+c.get('txt','')
            if '雅房' in t: ya+=1
            elif '套房' in t: taof+=1
            else: zh+=1
    return n,zh,taof,ya

def heat(t):
    d12=sum(1 for r in RENT if r['dist']==t['dist'] and r['date']>=CUT12)
    road=roadkey(t.get('road') or '') if t.get('road') else ''
    r24=sum(1 for r in RENT if r['dist']==t['dist'] and road and r.get('road') and (road in r['road'] or r['road'] in road) and r['date']>=CUT24)
    return d12,r24

def fmt_whole(r):
    a=re.sub(r'^高雄市[^區]{1,4}區','',r['addr']).translate(str.maketrans('０１２３４５６７８９','0123456789'))
    return f"{a} {r['ping']}坪 {r['rent']}元/月（{r['type']}，{r['date'][:7]}）"
def fmt_suite(r):
    a=re.sub(r'^高雄市[^區]{1,4}區','',r['addr']).translate(str.maketrans('０１２３４５６７８９','0123456789'))
    return f"{a} {suite_label(r['type'],r['kind'])} {r['ping']}坪 {r['rent']}元/月（{r['date'][:7]}）"

refs={}
for i,t in enumerate(H,1):
    w=rent_rows(t,True)[:3]; s=rent_rows(t,False)[:2]
    n,zh,tf,ya=supply((t['geo'][0],t['geo'][1]))
    d12,r24=heat(t)
    refs[f'H{i}']={'whole':[fmt_whole(r) for r in w],'suite':[fmt_suite(r) for r in s],
                   'supply':n,'szh':zh,'stf':tf,'sya':ya,'d12':d12,'r24':r24}
for i,t in enumerate(L,1):
    n,zh,tf,ya=supply((t['geo'][0],t['geo'][1]))
    d12,_=heat(t)
    refs[f'L{i}']={'supply':n,'szh':zh,'stf':tf,'sya':ya,'d12':d12}
json.dump(refs,open('/home/kevin/.hermes/cache/scratch/rent_refs.json','w'),ensure_ascii=False,indent=1)
for k in list(refs):
    v=refs[k]
    print(k,'招租',v['supply'],f"(整層{v['szh']}/套房{v['stf']}/雅房{v['sya']})",'區12月租',v['d12'],('同路段24月'+str(v.get('r24')) if 'r24' in v else ''))
    if 'whole' in v:
        for x in v['whole']: print('   整:',x[:70])
        for x in v['suite']: print('   分:',x[:70])
