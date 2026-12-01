import json, os, re, unicodedata, math
D=os.path.expanduser('~/Task1119A/data')
# 目標：新竹縣寶山鄉愛迪生路99巷2號 = (lng 121.0115037, lat 24.757897)
TLAT,TLNG=24.757897,121.0115037
door={tuple(k.split('|')):v for k,v in json.load(open(D+'/bs_door.json')).items()}  # v=(lng,lat)
def norm_addr(a):
    a=unicodedata.normalize('NFKC',a or '')
    a=a.replace('I-','號').replace('G-','巷')
    a=re.sub(r'^新竹縣?寶山鄉','',a)
    return a
def geo(addr):
    a=norm_addr(addr)
    m=re.match(r'^([\u4e00-\u9fa5]{2,12}路|[\u4e00-\u9fa5]{2,10}街)(\d+巷)?(\d+弄)?(\d+(?:之\d+)?)?號?', a)
    if not m: return None
    road,lan,nong,no=m.group(1),m.group(2) or '',m.group(3) or '',m.group(4) or ''
    if no:
        v=door.get((road,lan,nong,no))
        if v: return v
    # fallback: 巷/路 centroid
    pts=[vv for (r,l,nn,n2),vv in door.items() if r==road and ((lan and l==lan) or (not lan and not l))]
    if pts:
        return (sum(p[0] for p in pts)/len(pts), sum(p[1] for p in pts)/len(pts))
    return None
def dist(lng,lat):
    if lng is None: return None
    R=6371000.0
    p1,p2=math.radians(lat),math.radians(TLAT)
    dlng=math.radians(lng-TLNG); dlat=math.radians(lat-TLAT)
    h=math.sin(dlat/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dlng/2)**2
    return round(2*R*math.asin(math.sqrt(h)))
lv=json.load(open(D+'/lvr_baoshan.json'))
sale=[r for r in lv['sale'] if r['標的']!='土地']
land=[r for r in lv['sale'] if r['標的']=='土地']
rent=lv['rent']
def wp(v):  # 元/㎡ -> 萬/坪
    try: return float(v)*3.305785/10000
    except: return None
def build(pool, kind):
    out=[]
    for r in pool:
        g=geo(r['地址'])
        d=dist(*g) if g else None
        out.append({'kind':kind,'addr':r['地址'],'日':r['日'],'標的':r.get('標的',''),
                    '土地㎡':r['土地㎡'],'建物㎡':r['建物㎡'],'總價':r['總價'],'單價':r['單價'],
                    '萬坪':wp(r['單價']),'型態':r['型態'],'總層':r['總層'],'層':r['層'],'完成':r['完成'],
                    '非都':r.get('非都分區',''),'編':r.get('非都編定',''),
                    '備註':r['備註'][:60],'案號':r['案號'],'租金月':r.get('租金月',''),'latlng':g,'km':(d/1000 if d is not None else None)})
    return out
S=build(sale,'sale'); L=build(land,'land'); R=build(rent,'rent')
# 591 sale 寶山
hs=[json.loads(l) for l in open(D+'/hsx_sale.jsonl') if json.loads(l).get('section_name')=='寶山鄉']
H=[]
for r in hs:
    a=r.get('address') or ''
    g=geo(a) if a else None
    d=dist(*g) if g else None
    H.append({'kind':'591','id':r['houseid'],'addr':a or r.get('street_name',''),'title':(r.get('title') or '')[:40],
              'price':r.get('price'),'unitprice':r.get('unitprice'),'shape':r.get('shape_name'),
              'floor':r.get('floor'),'area':r.get('area'),'new':r.get('is_newhouse'),
              'latlng':g,'km':(d/1000 if d is not None else None)})
# 591 rent 寶山
rt=[json.loads(l) for l in open(D+'/hsx_rent_raw.jsonl')]
RT=[]
for r in rt:
    if '寶山' not in (r.get('addr','')+r.get('title','')+r.get('info','')): continue
    g=geo(r.get('addr',''))
    d=dist(*g) if g else None
    RT.append({'kind':'591rent','id':r['id'],'addr':r.get('addr',''),'title':r.get('title','')[:40],
               'price':r.get('price',''),'info':r.get('info','')[:80],'latlng':g,
               'km':(d/1000 if d is not None else None)})
json.dump({'sale':S,'land':L,'rent':R,'h591':H,'rent591':RT}, open(D+'/comps.json','w'), ensure_ascii=False)
def near(pool,km=3.0): return [x for x in pool if x.get('km') is not None and x['km']<=km]
# 同型透天/別墅買賣 3km
ed_sale=near(S); tt=[x for x in ed_sale if ('透天' in (x['型態'] or '') or '別墅' in (x['型態'] or ''))]
print('3km sale n=%d (透天/別墅 %d)'%(len(ed_sale),len(tt)))
ed_land=near(L); print('3km land n=%d'%len(ed_land))
ed_rent=near(R); print('3km rent n=%d'%len(ed_rent))
ed_591=[x for x in H if x.get('km') is not None and x['km']<=3]; print('3km 591sale n=%d'%len(ed_591))
print('591rent baoshan n=%d'%len(RT))
# 同巷
lane6=[x for x in S if x['addr'].replace('９９','99').find('愛迪生路99巷')==0 or '愛迪生路99巷' in unicodedata.normalize('NFKC',x['addr'])]
print('同巷99巷 sale:',[(x['addr'],x['日'],x['總價']) for x in lane6])
