# 1119A final analysis: 3km comps w/ distances, 造價殘值法拆解
import json, os, re, math, statistics as st, unicodedata
D=os.path.expanduser('~/Task1119A/data')
TLAT,TLNG=24.757897,121.0115037
door={tuple(k.split('|')):v for k,v in json.load(open(D+'/door2.json')).items()}  # (lng,lat)
def norm_addr(a):
    a=unicodedata.normalize('NFKC',a or '')
    a=a.replace('I-','號').replace('G-','巷')
    return re.sub(r'^新竹縣(寶山鄉|竹東鎮)','',a)
def geo(addr):
    a=norm_addr(addr)
    m=re.match(r'^([\u4e00-\u9fa5]{1,12}(?:路|街|道))(\d+巷)?(\d+弄)?(\d+(?:之\d+)?)?號?', a)
    if not m: return None
    road,lan,nong,no=m.group(1),m.group(2) or '',m.group(3) or '',m.group(4) or ''
    if no:
        v=door.get((road,lan,nong,no))
        if v: return v
    pts=[vv for (r,l,n2,n3),vv in door.items() if r==road and ((lan and l==lan) or (not lan and not l))]
    if pts: return (sum(p[0] for p in pts)/len(pts), sum(p[1] for p in pts)/len(pts))
    pts2=[vv for (r,l,n2,n3),vv in door.items() if r==road and not l]
    if pts2: return (sum(p[0] for p in pts2)/len(pts2), sum(p[1] for p in pts2)/len(pts2))
    return None
def dist(g):
    if not g: return None
    lat,lng=g  # door2 實測為 (lat,lng)
    R=6371000.0
    dlat=math.radians(lat-TLAT); dlng=math.radians(lng-TLNG)
    h=math.sin(dlat/2)**2+math.cos(math.radians(TLAT))*math.cos(math.radians(lat))*math.sin(dlng/2)**2
    return round(2*R*math.asin(math.sqrt(h)))
def f(v):
    try: return float(v)
    except: return 0.0
def wp(v):
    v=f(v); return v*3.305785/10000 if v else None
def yr(c):
    c=c or ''
    if re.match(r'^[1-9]\d{2}\d{4}$', c): return int(c[:3])+1911
    if re.match(r'^20\d{2}\d{4}$', c): return int(c[:4])
    return 0
def clean(x):
    b=x.get('備註','') or ''
    return not any(k in b for k in ('親友','親屬','合建','交換','特殊關係'))
lv=json.load(open(D+'/lvr_baoshan.json'))
sale=[r for r in lv['sale'] if r['標的']!='土地']
S=[]
for r in sale:
    d=dist(geo(r['地址'])); u=wp(r['單價'])
    if d is None or d>3000 or not u or u<3 or not clean(r): continue
    S.append({'addr':r['地址'],'日':r['日'],'地':f(r['土地㎡']),'建':f(r['建物㎡']),'總':f(r['總價']),
              '萬坪':u,'型':r['型態'],'年':yr(r['完成']),'非都':r['非都分區'],'編':r['非都編定'],
              '備':r['備註'][:30],'km':d/1000,'案':r['案號']})
tt=[x for x in S if '透天' in x['型'] or '別墅' in x['型']]
new=[x for x in tt if x['年']>=2021]; mid=[x for x in tt if 2011<=x['年']<2021]; old=[x for x in tt if 0<x['年']<2011]
def stat(pool):
    p=sorted(x['萬坪'] for x in pool)
    W=sum(x['建'] for x in pool); wa=sum(x['萬坪']*x['建'] for x in pool)/W if W else None
    return dict(n=len(pool), 中位=round(st.median(p),2) if p else None, 均值=round(st.mean(p),2) if p else None,
                P25=p[len(p)//4] if p else None, P75=p[3*len(p)//4] if p else None, 加權=round(wa,2) if wa else None)
print('== 3km 透天/別墅 實價分齡 ==')
print('新(≥2021)  ', stat(new))
print('中(2011-20) ', stat(mid))
print('舊(<2011)  ', stat(old))
sim=[x for x in new if 60<=x['地']/3.305785<=110 and 90<=x['建']/3.305785<=160]
print('新屋同規模  ', stat(sim))
for x in sorted(sim,key=lambda z:z['km'])[:14]:
    print(f"  {x['km']:5.2f}km {x['addr'][:23]:25} {x['日']} {x['總']/1e4:5.0f}萬 {x['萬坪']:6.2f}萬/坪 地{x['地']/3.305785:5.1f} 建{x['建']/3.305785:5.1f} {x['年']} {x['非都']}{x['編']} {x['案'][:20]}")
# 租賃
rows=json.load(open(D+'/lvr_rent2.json'))
Rr=[]
for r in rows:
    d=dist(geo(r['地址']))
    if d is None or d>3000: continue
    Rr.append({'addr':r['地址'],'km':d/1000,'月':f(r['月租']),'建':f(r['建物㎡']),'型':r['型態'],'層':r['層'],
               '年':yr(r['完成']),'日':r['日'],'期間':r['期間'],'總額':f(r['總額']),'案':r['案號']})
tt_r=[x for x in Rr if '透天' in x['型'] and x['月']>3000 and '全' in (x['層'] or '')]
part=[x for x in Rr if '透天' in x['型'] and x['月']>3000 and '全' not in (x['層'] or '')]
print('== 3km 租賃（實價 c 檔，月租=總額/期間） ==')
if tt_r:
    ms=sorted(x['月'] for x in tt_r)
    print(f"整棟透天 n={len(ms)} 中位={st.median(ms):.0f} P25={ms[len(ms)//4]:.0f} P75={ms[3*len(ms)//4]:.0f} 均值={st.mean(ms):.0f}")
    for x in sorted(tt_r,key=lambda z:z['km'])[:10]:
        print(f"  {x['km']:5.2f}km {x['addr'][:23]:25} 月租{x['月']:7.0f} 建{x['建']/3.305785:5.1f}坪 {x['年']} {x['期間'][:24]} {x['案'][:20]}")
if part:
    ms=sorted(x['月'] for x in part)
    print(f"透天分層 n={len(ms)} 中位={st.median(ms):.0f}")
# 591 掛牌 3km 透天/別墅 出售
hs=[json.loads(l) for l in open(D+'/hsx_sale.jsonl') if json.loads(l).get('section_name') in ('寶山鄉','竹東鎮')]
H=[]
for r in hs:
    d=dist(geo(r.get('address') or r.get('street_name') or ''))
    if d is None or d>3000: continue
    H.append({'id':r['houseid'],'km':d/1000,'price':f(r.get('price')),'shape':r.get('shape_name'),
              'up':f(r.get('unitprice')),'title':(r.get('title') or '')[:36],'addr':(r.get('address') or r.get('street_name') or '')[:22],
              'floor':r.get('floor')})
tt591=[x for x in H if '透天' in (x['shape'] or '') or '別墅' in (x['shape'] or '')]
print(f"== 3km 591掛牌 透天/別墅 n={len(tt591)} 開價中位={st.median(sorted(x['price'] for x in tt591 if x['price'])):.0f}萬")
# 591 掛牌出租（寶山全縣）
rt=[json.loads(l) for l in open(D+'/hsx_rent_raw.jsonl')]
b591=[r for r in rt if '寶山' in (r.get('addr','')+r.get('title',''))]
print('== 591 出租 寶山 n=', len(b591))
for r in b591:
    d=dist(geo(r.get('addr','')))
    print(f"  {('%.2fkm'%(d/1000)) if d else 'n/a':>8} 591#{r['id']} {r['price']} {r['title'][:30]} {r.get('addr','')[:22]}")
# 純土交叉驗證: 寶山 lvr 純土地 丙種建築用地 / 邻近段
land=[r for r in lv['sale'] if r['標的']=='土地']
c3=[r for r in land if '丙種' in (r.get('非都編定') or '')]
print('== 純土地(丙種建築用地) n=', len(c3))
ups=sorted(wp(r['單價']) for r in c3 if wp(r['單價']) and 1<wp(r['單價'])<80)
if ups:
    print(f"   萬/坪 中位={st.median(ups):.2f} P25={ups[len(ups)//4]:.2f} P75={ups[3*len(ups)//4]:.2f} n={len(ups)}")
for r in sorted(c3, key=lambda z:z['日'], reverse=True)[:10]:
    sec=re.match(r'^([\u4e00-\u9fa5]{1,3}段)', unicodedata.normalize('NFKC',r['地址']))
    print(f"   {r['日']} {r['地址'][:20]:22} {f(r['土地㎡'])/3.305785:6.1f}坪 {f(r['總價'])/1e4:6.0f}萬 {wp(r['單價']):6.2f}萬/坪 {sec.group(1) if sec else ''} {r['案號'][:20]}")
# 591 土地掛牌 寶山 建地/保留地
ld=[json.loads(l) for l in open(D+'/hsx_land_raw.jsonl')]
lb=[r for r in ld if '寶山' in (r.get('loc','')+r.get('title',''))]
print('== 591 土地掛牌(寶山) n=', len(lb))
for r in sorted(lb, key=lambda z:-(z.get('price') or 0))[:14]:
    print(f"   591#{r['id']} {r.get('ltype','')} {r.get('urban','')} {r.get('price')}萬 {r.get('ping')}坪 {(r.get('loc') or '')[:24]} {(r.get('title') or '')[:22]}")
json.dump({'tt':tt,'new':new,'sim':sim,'rent_tt':tt_r,'h591tt':tt591}, open(D+'/final_comps.json','w'), ensure_ascii=False)
print('DONE')
