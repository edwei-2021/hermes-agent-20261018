import json, os, re, math, unicodedata
W='/home/kevin/.hermes/cache/browser-use/workspace/20261116_164606_93ad2c6b'
D=os.path.expanduser('~/Task1119A/data')
all=json.load(open(W+'/sinyi_sale_bs.json'))
# geo helpers (same as report)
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
    R=6371000.0
    dlat=math.radians(g[0]-TLAT); dlng=math.radians(math.radians(0)+ (g[1]-TLNG)*math.pi/180)
    dl2=(g[1]-TLNG)*math.pi/180
    h=math.sin(dlat/2)**2+math.cos(math.radians(TLAT))*math.cos(math.radians(g[0]))*math.sin(dl2/2)**2
    return round(R*2*math.asin(math.sqrt(h)))
TYPE=r'(透天|華廈|公寓|別墅|别墅|店鋪|店面|產品增建|大樓|土地|車位|廠房|辦公)'
out=[]
for code,txt in all.items():
    t='|'+txt
    maddr=re.search(r'新竹縣寶山鄉([\u4e00-\u9fa5A-Za-z0-9\-之]{0,25}?(?:路|街|道|段)(?:\d+巷)?(?:\d+弄)?(?:\d+(?:之\d+)?)?號?)', txt)
    addr=maddr.group(1) if maddr else ''
    typ=(re.search(TYPE+r'\d', txt) or re.search(TYPE, txt))
    typ=typ.group(1) if typ else ''
    age=(re.search(r'([0-9]{1,2}\.[0-9])年', txt) or [None,None])[1]
    area=(re.search(r'建坪\|([0-9.]+)', txt) or [None,None])[1]
    prices=[int(p.replace(',','')) for p in re.findall(r'([0-9,]{2,9})萬', txt)]
    lo=min(prices) if prices else None
    hi=max(prices) if prices else None
    d=dist(geo(addr)) if addr else None
    title=txt.split('新竹縣')[0][:26]
    out.append(dict(code=code,title=title,addr=addr,type=typ,age=age,area=float(area) if area else None,
                    lo=lo,hi=hi,km=None if d is None else round(d/1000,2)))
# 591 overlap: match by (addr normalized core, price within 1%)
rows591=[json.loads(l) for l in open(D+'/hsx_sale.jsonl')]
bs591={}
for r in rows591:
    if r.get('section_name')!='寶山鄉': continue
    a=norm_addr((r.get('address') or '')).split('巷')[0].split('弄')[0]
    bs591.setdefault(re.sub(r'\d+.*$','',a), []).append(float(r.get('price') or 0))
def in591(o):
    if not o['addr'] or not o['lo']: return False
    core=re.sub(r'\d+.*$','',norm_addr(o['addr']))
    for p in bs591.get(core,[]):
        if abs(p-o['lo'])/max(p,1) < 0.03: return True
    return False
for o in out: o['in591']=in591(o)
out.sort(key=lambda o:(o['km'] if o['km'] is not None else 99))
uniq=sum(1 for o in out if not o['in591'])
print('sinyi 72件; 地址可定位', sum(1 for o in out if o['km'] is not None), '; 591未見(價格+路段比對):', uniq)
print('3km內:', sum(1 for o in out if o['km'] is not None and o['km']<=3))
print('愛迪生路:', [o['code'] for o in out if '愛迪生' in o['addr']])
for o in out[:40]:
    print(f"{o['km']}km {o['code']} {o['type']:4s} {o['lo']}萬 建{o['area']} 屋{o['age']} 591有:{'Y' if o['in591'] else 'N'} {o['addr']} | {o['title']}")
json.dump(out, open(D+'/sinyi_sale_bs.json','w'), ensure_ascii=False, indent=0)
