#!/usr/bin/env python3
# 嘉義市(i)+嘉義縣(q) 實價買賣索引 12季 → lvr_cy.pkl = (H_list, L_list)
# 嘉義市 鄉鎮市區欄=「嘉義市」，東/西/北區由門牌 parse；無區者以路段→區映射回填，仍無則 _dist='嘉義市'
import csv, glob, os, re, pickle, collections
PSM=3.3057855
CSVDIR=os.path.expanduser('~/.hermes/cache/lvr/csv')
QTR={'112S4':'2023Q4','113S1':'2024Q1','113S2':'2024Q2','113S3':'2024Q3','113S4':'2024Q4',
     '114S1':'2025Q1','114S2':'2025Q2','114S3':'2025Q3','114S4':'2025Q4',
     '115S1':'2026Q1','115S2':'2026Q2','115S3':'2026Q3'}
FW=str.maketrans('０１２３４５６７８９','0123456789')
def load(path):
    with open(path, encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))
def roc_date(s):
    s=(s or '').translate(FW).replace('/','').replace('-','')
    m=re.match(r'^(\d{3})(\d{2})(\d{2})$', s)
    if not m: return None
    y,mo,d=int(m.group(1))+1911,int(m.group(2)),int(m.group(3))
    if not (1<=mo<=12 and 1<=d<=31): return None
    return f"{y}-{mo:02d}-{d:02d}"
def roc_year(s):
    s=(s or '').translate(FW).replace('/','').replace('-','')
    m=re.match(r'^(\d{3})', s)
    return int(m.group(1))+1911 if m else None
def city_of(addr):
    a=(addr or '').translate(FW)
    if a.startswith('嘉義市'): return '嘉義市'
    if a.startswith('嘉義縣'): return '嘉義縣'
    return None
def roadbase(addr, dist):
    a=(addr or '').translate(FW)
    a=re.sub(r'^(嘉義市|嘉義縣)+','',a)
    m=re.match(r'^(東區|西區|北區|[\u4e00-\u9fa5]{1,3}(?:市|鄉|鎮))',a)
    if m: a=a[len(m.group(1)):]
    m=re.match(r'(.+?(?:路|街|道|區|巷))(?=\d|$)', a)
    if not m: return ''
    rb=m.group(1)
    rb=re.sub(r'\d+巷$','',rb)
    return rb
def dist_of(addr):
    a=(addr or '').translate(FW)
    if a.startswith('嘉義市'):
        m=re.search(r'(東區|西區|北區)',a)
        return m.group(1) if m else '嘉義市'
    m=re.match(r'^嘉義縣([\u4e00-\u9fa5]{1,3}(?:市|鄉|鎮))',a)
    return m.group(1) if m else None
CYX={'太保市','朴子市','大林鎮','民雄鄉','水上鄉','中埔鄉','竹崎鄉','梅山鄉','番路鄉','阿里山鄉',
     '新港鄉','六腳鄉','東石鄉','布袋鎮','義竹鄉','溪口鄉','鹿草鄉','大埔鄉','東區','西區','北區'}
def norm_dist(d):
    if d in CYX: return d
    for x in sorted(CYX,key=len,reverse=True):
        if d.startswith(x): return x
    return d
rows=[]
for q in sorted(glob.glob(CSVDIR+'/*/')):
    key=os.path.basename(q.rstrip('/'))
    for letter in ('i','q'):
        p=q+letter+'_lvr_land_a.csv'
        if not os.path.exists(p): continue
        for r in load(p):
            d=r.get('交易標的','')
            if not (d.startswith('房地') or d=='土地'): continue
            addr=r.get('土地位置建物門牌','')
            city=city_of(addr) or ('嘉義市' if letter=='i' else '嘉義縣')
            dist=norm_dist(dist_of(addr) or r.get('鄉鎮市區',''))
            if dist in ('嘉義市','The villages and towns urban district','') and letter=='q': continue
            if 'The villages' in str(r.get('鄉鎮市區','')): continue
            r['_city']=city
            r['_q']=QTR.get(key,key)
            r['_dist']=dist
            r['_date']=roc_date(r.get('交易年月日',''))
            r['_road']=roadbase(addr, dist)
            try:
                tot=float(r['總價元']); park=float(r.get('車位總價元') or 0)
                area=float(r['建物移轉總面積平方公尺'] or 0); parea=float(r.get('車位移轉總面積平方公尺') or 0)
                if d=='土地':
                    la=float(r['土地移轉總面積平方公尺'])
                    r['_ping']=round(la/PSM,1)
                    r['_unit']=round(tot/la*PSM/10000,2) if la>0 else None
                    rows.append(('L',r))
                else:
                    a=area-parea if area-parea>0 else area
                    r['_ping']=round(area/PSM,1)
                    r['_unit']=round((tot-park)/a*PSM/10000,2) if a>0 else None
                    r['_yr']=roc_year(r.get('建築完成年月',''))
                    rows.append(('H',r))
            except (ValueError, KeyError, ZeroDivisionError):
                continue
# 路段→區 回填（嘉義市 unresolved rows；買賣檔多缺區名，借租賃檔路段→區映射）
road2dist=collections.defaultdict(collections.Counter)
try:
    for x in pickle.load(open('/home/kevin/.hermes/cache/lvr/lvr_rent_cy.pkl','rb')):
        if x['dist'] in ('東區','西區','北區') and x['road']:
            road2dist[('嘉義市',x['road'])][x['dist']]+=1
except FileNotFoundError: pass
for k,r in rows:
    if r['_dist'] not in ('嘉義市','') and r['_road']:
        road2dist[(r['_city'],r['_road'])][r['_dist']]+=1
fixed=0
for k,r in rows:
    if r['_dist']=='嘉義市' and r['_road']:
        c=road2dist.get(('嘉義市',r['_road']))
        if c: r['_dist']=c.most_common(1)[0][0]; fixed+=1
print('road->dist filled:',fixed)
bld=[r for k,r in rows if k=='H']; lnd=[r for k,r in rows if k=='L']
print('CY 房地:', len(bld), ' 土地:', len(lnd))
print(collections.Counter(r['_dist'] for r in bld).most_common(25))
print('unresolved 嘉義市 rows:', sum(1 for r in bld+lnd if r['_dist']=='嘉義市'))
pickle.dump((bld,lnd), open('/home/kevin/.hermes/cache/scratch/lvr_cy.pkl','wb'))
print('saved lvr_cy.pkl')
