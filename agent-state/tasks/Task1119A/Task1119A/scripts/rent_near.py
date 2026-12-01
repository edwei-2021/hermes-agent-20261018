import json, os, re, math, statistics as st, unicodedata
D=os.path.expanduser('~/Task1119A/data')
TLAT,TLNG=24.757897,121.0115037
door={tuple(k.split('|')):v for k,v in json.load(open(D+'/door2.json')).items()}
def norm_addr(a):
    a=unicodedata.normalize('NFKC',a or '').replace('I-','號').replace('G-','巷')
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
    return None
def dist(g):
    if not g: return None
    lat,lng=g
    R=6371000.0
    dlat=math.radians(lat-TLAT); dlng=math.radians(lng-TLNG)
    h=math.sin(dlat/2)**2+math.cos(math.radians(TLAT))*math.cos(math.radians(lat))*math.sin(dlng/2)**2
    return round(R*2*math.asin(math.sqrt(h)))
rows=json.load(open(D+'/lvr_rent2.json'))
near=[]
for r in rows:
    d=dist(geo(r['地址']))
    if d is None or d>3000: continue
    near.append((d,r))
near.sort(key=lambda z:z[0])
print('3km內 租賃實登 n=',len(near))
period_samples=[r['期間'] for d,r in near[:8]]
print('期間 samples:', period_samples[:5])
def num(v):
    try: return float(v)
    except: return 0
tt=[x for x in near if '透天' in x[1]['型態']]
print('透天 n=',len(tt))
for d,r in tt[:14]:
    print(f"  {d/1000:4.2f}km {r['地址'][:22]:24} 總額{num(r['總額'])/1e4:6.1f}萬 期間[{r['期間'][:30]}] 月租{r['月租']} 建{num(r['建物㎡'])/3.305785:5.1f}坪 層[{r['層']}] {r['案號'][:20]}")
ms=[float(x[1]['月租']) for x in near if x[1]['月租'] and num(x[1]['月租'])>2000]
if ms:
    ms.sort()
    print(f"全3km月租 n={len(ms)} 中位={st.median(ms):.0f} P25={ms[len(ms)//4]:.0f} P75={ms[3*len(ms)//4]:.0f}")
ttm=[float(x[1]['月租']) for x in tt if x[1]['月租'] and num(x[1]['月租'])>2000]
if ttm:
    ttm.sort()
    print(f"透天月租 n={len(ttm)} 中位={st.median(ttm):.0f} P25={ttm[len(ttm)//4]:.0f} P75={ttm[3*len(ttm)//4]:.0f}", ttm)
