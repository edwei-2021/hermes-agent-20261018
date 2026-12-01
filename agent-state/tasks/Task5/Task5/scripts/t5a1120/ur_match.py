# 1110A 文字軌比對：R12列管 / R04審議 / R05公办 對 176 標的
import json,re,glob,html
FW=str.maketrans('０１２３４５６７８９','0123456789')
def norm(s):
    s=str(s).translate(FW)
    s=re.sub(r'\s+','',s)
    s=s.replace('臺','台')
    return s
core=json.load(open('/home/kevin/Task5/data/t5a1120/1110a1120_core.json',encoding='utf-8'))
def road_of(addr):
    s=re.sub(r'\s+','',(addr or '')).replace('臺','台')
    m=re.search(r'市(.{1,3}區)(.+)',s)
    if not m: return '', ''
    rest=m.group(2)
    mm=re.match(r'([\u4e00-\u9fa5]+?(?:路|街|大道|巷))(?:(\d+巷))?',rest)
    if not mm: return rest[:6],''
    return mm.group(1), mm.group(2) or ''
texts=[]
for tag,fp in (('R12','/home/kevin/共同任務1110A/data/r12_text.jsonl'),
               ('R04','/home/kevin/共同任務1110A/data/r04_text.jsonl')):
    try:
        for l in open(fp,encoding='utf-8'):
            d=json.loads(l)
            if d.get('text'): texts.append((tag,d['file'],norm(d['text'])))
    except FileNotFoundError: pass
for fp in glob.glob('/mnt/d/h-data/ur-pool/R05/cases/*.html'):
    t=re.sub(r'<[^>]+>',' ',html.unescape(open(fp,encoding='utf-8',errors='ignore').read()))
    texts.append(('R05',fp,norm(t)))
print('文字庫:',len(texts))
# 地址詞：路段名 + 巷
for t in core:
    road,alley=road_of(t['addr'])
    hits={'R12':[],'R04':[],'R05':[]}
    if road and len(road)>=3:
        for tag,f,tx in texts:
            if road in tx:
                dist=(t.get('district') or '').replace('市','').replace('臺','台')
                strong=alley and (road+alley in tx)
                if strong:
                    hits[tag].append({'file':f,'lv':'巷級'})
                elif dist and dist in tx:
                    hits[tag].append({'file':f,'lv':'同區路段級'})
    t['txt_hits']={k:v[:6] for k,v in hits.items() if v}
json.dump(core,open('/home/kevin/Task5/data/t5a1120/1110a1120_matched.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
import collections
c=collections.Counter()
for t in core:
    for k,v in (t.get('txt_hits') or {}).items(): c[k]+=1
print('命中件數:',dict(c))
print('R12巷級:',sum(1 for t in core if any(h['lv']=='巷級' for h in (t.get('txt_hits') or {}).get('R12',[]))))
