#!/usr/bin/env python3
# 台南版 index（比照 index.py 高雄）：d_lvr_land_a.csv 12季 → lvr_tn.pkl
import csv, glob, os, re, pickle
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
def roadbase(addr, dist):
    a=(addr or '').translate(FW)
    a=re.sub(r'^臺南市|^台南市','',a)
    if dist and a.startswith(dist): a=a[len(dist):]
    m=re.match(r'(.+?(?:路|街|道|區|巷))(?=\d|$)', a)
    if not m: return ''
    rb=m.group(1)
    rb=re.sub(r'\d+巷$','',rb)
    return rb
bld=[]; lnd=[]
for q in sorted(glob.glob(CSVDIR+'/*/')):
    key=os.path.basename(q.rstrip('/'))
    p=q+'d_lvr_land_a.csv'
    if not os.path.exists(p): continue
    for r in load(p):
        d=r.get('交易標的','')
        if not (d.startswith('房地') or d=='土地'): continue
        r['_q']=QTR.get(key,key)
        r['_dist']=r.get('鄉鎮市區','')
        r['_date']=roc_date(r.get('交易年月日',''))
        addr=r.get('土地位置建物門牌','')
        r['_road']=roadbase(addr, r['_dist'])
        try:
            tot=float(r['總價元']); park=float(r.get('車位總價元') or 0)
            area=float(r['建物移轉總面積平方公尺'] or 0); parea=float(r.get('車位移轉總面積平方公尺') or 0)
            if d=='土地':
                la=float(r['土地移轉總面積平方公尺'])
                r['_ping']=round(la/PSM,1)
                r['_unit']=round(tot/la*PSM/10000,2) if la>0 else None
                lnd.append(r)
            else:
                a=area-parea if area-parea>0 else area
                r['_ping']=round(area/PSM,1)
                r['_unit']=round((tot-park)/a*PSM/10000,2) if a>0 else None
                r['_yr']=roc_year(r.get('建築完成年月',''))
                bld.append(r)
        except (ValueError, KeyError, ZeroDivisionError):
            continue
print("TN 房地:", len(bld), " 土地:", len(lnd))
import collections
print(collections.Counter(r['_dist'] for r in bld).most_common(10))
print(collections.Counter(r['建物型態'] for r in bld).most_common(6))
pickle.dump((bld,lnd), open('/home/kevin/.hermes/cache/scratch/lvr_tn.pkl','wb'))
print("saved lvr_tn.pkl")
