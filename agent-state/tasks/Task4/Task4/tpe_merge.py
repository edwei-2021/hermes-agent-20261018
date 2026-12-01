#!/usr/bin/env python3
# 合併 v2 + 新掃描（以 houseid 去重，v2 欄位優先）→ tpe_house_all.jsonl
import json, re
S='/home/kevin/.hermes/cache/scratch/mrt/'
def hid(u):
    m=re.search(r'/(\d{6,})\.html',u); return m.group(1) if m else u.split('/')[-1]
allr={}
for l in open(S+'tpe_house_v2.jsonl'):
    r=json.loads(l); r['houseid']=hid(r['url']); r.setdefault('addr',''); allr[r['houseid']]=r
n_new=0
for l in open(S+'tpe_house_591.jsonl'):
    r=json.loads(l); h=hid(r['url'])
    if h in allr:
        # v2 缺 addr 時用新資料補
        if not allr[h].get('addr') and r.get('road'): allr[h]['addr']=r['road']
        continue
    m={'houseid':h,'dist':r['dist'],'shape':r.get('type',''),'addr':r.get('road',''),
       'price':r.get('price'),'unit':r.get('unit'),'ping':r.get('ping'),
       'age':(int(r['yr']) if str(r.get('yr','')).isdigit() else None),
       'room':r.get('lay',''),'floor':r.get('fl',''),'park':r.get('park'),
       'url':r['url'],'title':''}
    allr[h]=m; n_new+=1
with open(S+'tpe_house_all.jsonl','w') as f:
    for r in allr.values(): f.write(json.dumps(r,ensure_ascii=False)+'\n')
import collections
c=collections.Counter(r['dist'] for r in allr.values())
noaddr=sum(1 for r in allr.values() if not r.get('addr'))
print('total unique:',len(allr),'| added from new scan:',n_new,'| no addr:',noaddr)
print(dict(c))
