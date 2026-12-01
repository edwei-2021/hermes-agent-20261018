#!/usr/bin/env python3
# 建嘉義市(i)+嘉義縣(q)租賃實價索引 12季 *_lvr_land_c.csv → lvr_rent_cy.pkl
import csv, glob, pickle, re, collections, os
FW=str.maketrans('０１２３４５６７８９','0123456789')
def roadbase(addr, letter):
    a=addr.translate(FW)
    a=re.sub(r'^(嘉義市|嘉義縣)+','',a)
    m=re.match(r'^(東區|西區|北區|[\u4e00-\u9fa5]{1,3}(?:市|鄉|鎮))(.*)$',a)
    if m:
        dist,rest=m.group(1),m.group(2)
    elif letter=='i':
        dist,rest='嘉義市',a   # 嘉義市門牌常缺區名，保留整市
    else:
        return None,None
    rm=re.match(r'^([\u3400-\u9fff]+?(?:路|街|巷|道|區|段|大道))',rest)
    return dist,(rm.group(1) if rm else None)
rows=[]
for f in sorted(glob.glob(os.path.expanduser('~/.hermes/cache/lvr/csv/*/[iq]_lvr_land_c.csv'))):
    season=f.split('/csv/')[1][:5]
    letter=f.split('/')[-1][0]
    with open(f,encoding='utf-8-sig') as fh:
        for r in csv.DictReader(fh):
            d=r.get('租賃年月日') or ''
            if not re.match(r'^\d{6,7}$',d): continue
            y=int(d[:3])+1911; mo=int(d[3:5]); day=int(d[5:7])
            if not(1<=mo<=12 and 1<=day<=31): continue
            addr=(r.get('土地位置建物門牌') or '').strip()
            dist,road=roadbase(addr, letter)
            if not dist: continue
            try:
                area=float(r.get('建物總面積平方公尺') or 0)
                rent=float(r.get('總額元') or 0)
                park=float(r.get('車位總額元') or 0)
            except ValueError: continue
            if rent<=0 or area<=0: continue
            yr=(r.get('建築完成年月') or '').strip()
            byr=int(yr[:3])+1911 if re.match(r'^\d{6,7}$',yr) else None
            rows.append({'dist':dist,'date':f'{y}-{mo:02d}-{day:02d}','addr':addr,'road':road,
                'ping':round(area/3.3057855,1),'rent':int(rent-park),'park':int(park),
                'type':(r.get('建物型態') or '').split('(')[0],
                'kind':(r.get('出租型態') or '').strip(),
                'serv':(r.get('租賃住宅服務') or '').strip(),
                'rooms':r.get('建物現況格局-房') or '','byr':byr,'season':season})
print('租賃筆數',len(rows))
# 路段→區 回填（嘉義市 unresolved rows）
road2dist=collections.defaultdict(collections.Counter)
for x in rows:
    if x['dist'] not in ('嘉義市','') and x['road']:
        road2dist[x['road']][x['dist']]+=1
fixed=0
for x in rows:
    if x['dist']=='嘉義市' and x['road']:
        c=road2dist.get(x['road'])
        if c and c.most_common(1)[0][0] in ('東區','西區','北區'):
            x['dist']=c.most_common(1)[0][0]; fixed+=1
print('road->dist filled:',fixed,' unresolved:',sum(1 for x in rows if x['dist']=='嘉義市'))
print(collections.Counter(x['dist'] for x in rows).most_common(25))
print(collections.Counter(x['kind'] for x in rows).most_common())
CYX={'太保市','朴子市','大林鎮','民雄鄉','水上鄉','中埔鄉','竹崎鄉','梅山鄉','番路鄉','阿里山鄉',
     '新港鄉','六腳鄉','東石鄉','布袋鎮','義竹鄉','溪口鄉','鹿草鄉','大埔鄉','東區','西區','北區'}
def norm_dist(d):
    if d in CYX: return d
    for x in sorted(CYX,key=len,reverse=True):
        if d.startswith(x): return x
    return d
for x in rows: x['dist']=norm_dist(x['dist'])
print(collections.Counter(x['type'] for x in rows).most_common(8))
pickle.dump(rows,open('/home/kevin/.hermes/cache/lvr/lvr_rent_cy.pkl','wb'))
print('saved lvr_rent_cy.pkl')
