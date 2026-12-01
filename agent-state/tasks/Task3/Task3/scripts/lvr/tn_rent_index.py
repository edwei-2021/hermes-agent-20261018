#!/usr/bin/env python3
# 台南版租賃索引（比照 rent_index.py）：d_lvr_land_c.csv 12季 → lvr_rent_tn.pkl
import csv, glob, pickle, re

FW=str.maketrans('０１２３４５６７８９','0123456789')
def roadbase(addr):
    a=addr.translate(FW)
    a=re.sub(r'^臺南市|^台南市','',a)
    m=re.match(r'^(.{1,4}區)(.+?)(?:[之0-9]|$)',a)
    if not m: return None,None
    dist,rest=m.group(1),m.group(2)
    rm=re.match(r'^([\u3400-\u9fff]+?(?:路|街|巷|道|區|段|大道))',rest)
    return dist,(rm.group(1) if rm else None)

rows=[]
for f in sorted(glob.glob('/home/kevin/.hermes/cache/lvr/csv/*/d_lvr_land_c.csv')):
    season=f.split('/csv/')[1][:5]
    with open(f,encoding='utf-8-sig') as fh:
        for r in csv.DictReader(fh):
            d=r.get('租賃年月日') or ''
            if not re.match(r'^\d{6,7}$',d): continue
            y=int(d[:3])+1911; mo=int(d[3:5]); day=int(d[5:7])
            if not(1<=mo<=12 and 1<=day<=31): continue
            addr=(r.get('土地位置建物門牌') or '').strip()
            dist,road=roadbase(addr)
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
print('TN 租賃筆數',len(rows))
from collections import Counter
print(Counter(x['kind'] for x in rows).most_common())
print(Counter(x['type'] for x in rows).most_common(8))
pickle.dump(rows,open('/home/kevin/.hermes/cache/lvr/lvr_rent_tn.pkl','wb'))
print('saved lvr_rent_tn.pkl')
