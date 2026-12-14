#!/usr/bin/env python3
# 任務1212 分析（沿用池版，12-13）— 實價3年銷售公寓 + 租賃套房 + 591在租套房
# 中心 C=(24.820798,120.975245)＝新竹市北區光田里水田街206巷47號
# 正典源：/mnt/d/h-data/lvr-cache/season/ 112S4~115S3（3年12季），新竹=o_lvr_land_a/b.csv
# 座標定錨：~/Task1212/data/hszcity_door.db（新竹市門牌21萬筆，12-12 data.gov.tw 抓）
import json, sqlite3, zipfile, csv, io, math, os, re, unicodedata
D=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/data/'
SEA='/mnt/d/h-data/lvr-cache/season/'
C=(24.820798,120.975245)
SEASONS=['112S4','113S1','113S2','113S3','113S4','114S1','114S2','114S3','114S4','115S1','115S2','115S3']
def norm(s): return unicodedata.normalize('NFKC',str(s or '')).strip()
def dist(lat,lng):
    R=6371000;p1,p2=math.radians(C[0]),math.radians(lat);dp=p2-p1;dl=math.radians(lng-C[1])
    x=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(x))
db=sqlite3.connect(D+'hszcity_door.db')
# door(a,b,c,d)=(地址, lat, lng, 區)
def strip_city(a):
    a=norm(a).replace(' ','')
    a=re.sub(r'^新竹市(東區|北區|香山區)','',a)
    return a
def door_hit(addr):
    a=strip_city(addr)
    if not a: return None
    r=db.execute("select lat,lon from door where addr=?",(a,)).fetchone()
    if r: return (r[0],r[1],'exact')
    m=re.match(r'^(.+?(?:路|街|巷|弄|道)(?:\d+巷)*(?:\d+弄)?)((?:\d+)(?:之\d+)?)(號.*)?$', a)
    if m:
        base,hn=m.group(1),m.group(2)
        r=db.execute("select lat,lon from door where addr like ? limit 1",(f'{base}{hn}號%',)).fetchone()
        if r: return (r[0],r[1],'addr')
        # 巷/路口級：取該巷平均
        m2=re.match(r'^(.+?(?:路|街|道)(?:一段|二段|三段|四段)?)(\d+巷.*)$', a)
        if m2:
            rows=db.execute("select lat,lon from door where addr like ?",(m2.group(1)+m2.group(2)[:4]+'%',)).fetchall()
            if rows:
                la=sum(x[0] for x in rows)/len(rows); ln=sum(x[1] for x in rows)/len(rows)
                return (la,ln,'lane~')
    m3=re.match(r'^(.+?(?:路|街|道)(?:一段|二段|三段|四段)?)', a)
    if m3:
        rows=db.execute("select lat,lon from door where addr like ?",(m3.group(1)+'%',)).fetchall()
        if rows:
            la=sum(x[0] for x in rows)/len(rows); ln=sum(x[1] for x in rows)/len(rows)
            return (la,ln,'road~')
    return None
def fl_chn(t):
    t=norm(t)
    CN={'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'十':10}
    if not t: return None
    if '地' in t: return -1
    m=re.match(r'^(\d+)',t)
    if m: return int(m.group(1))
    m=re.match(r'^([一二三四五六七八九十]+)層?',t)
    if m:
        s=m.group(1)
        if s=='十': return 10
        if s.startswith('十'): return 10+CN.get(s[1],0)
        return CN.get(s[-1],0) if len(s)==1 else CN.get(s[0],0)*10+ (CN.get(s[-1],0) if len(s)>2 and s[1]=='一' else 0)
    return None
def m2p(m):
    try: return round(float(m)/3.0215,1)
    except: return None
def read_season(season, fname):
    z=zipfile.ZipFile(SEA+season+'.zip')
    if fname not in z.namelist(): return []
    txt=z.read(fname).decode('utf-8-sig',errors='replace')
    rd=csv.DictReader(io.StringIO(txt))
    rows=list(rd)
    return [r for r in rows if norm(r.get('鄉鎮市區'))!='The villages and towns urban district']
# ---- A) 3年實價 公寓（建物型態=公寓(5樓含以下無電梯)） ----
aps=[]
for s in SEASONS:
    for r in read_season(s,'o_lvr_land_a.csv'):
        if '公寓' not in norm(r.get('建物型態')): continue
        if '土地' == norm(r.get('交易標的')): continue
        hit=door_hit(r.get('土地位置建物門牌'))
        dd=dist(*hit[:2]) if hit else None
        if dd is None or dd>1000: continue
        price=int(float(r.get('總價元') or 0)); area=m2p(r.get('建物移轉總面積平方公尺'))
        up=m2p(float(r.get('單價元平方公尺') or 0)) if r.get('單價元平方公尺') else None
        ymd=norm(r.get('交易年月日'))
        aps.append(dict(season=s,ymd=ymd,addr=r.get('土地位置建物門牌'),floor=norm(r.get('移轉層次')),
            fl_no=fl_chn(r.get('移轉層次')),floorTotal=r.get('總樓層數'),
            room=r.get('建物現況格局-房'),hall=r.get('建物現況格局-廳'),bath=r.get('建物現況格局-衛'),
            price_w=round(price/10000,0),area_p=area,upw=up,geo=hit[2],dist=round(dd),
            remark=norm(r.get('備註')),no=r.get('編號')))
aps=[a for a in aps if a['price_w'] and a['price_w']>30]
print('A) 1km 內 3年實價登錄公寓 n=', len(aps))
ps=sorted(a['price_w'] for a in aps); us=sorted(a['upw'] for a in aps if a['upw'])
if ps: print('   總價 中位%d萬 區間%s~%s｜單價 中位%.1f萬/坪 (n=%d)' % (ps[len(ps)//2],ps[0],ps[-1],us[len(us)//2],len(us)))
json.dump(aps, open(D+'lvr_ap_1km.json','w'), ensure_ascii=False)
# 逐巷明细供報告
from collections import Counter
cr=Counter()
for a in aps:
    m=re.match(r'^新竹市(..區)?(.+?(?:路|街|道)(?:一段|二段|三段|四段)?)(\d+巷)?', norm(a['addr']))
    key=(m.group(2) if m else '?')+(m.group(3) or '') if m else '?'
    cr[key]+=1
print('   路段分佈:', dict(cr.most_common(25)))
# ---- B) 租賃（實登）----
rents=[]
for s in SEASONS:
    for r in read_season(s,'o_lvr_land_b.csv'):
        if norm(r.get('交易標的'))!='租賃': continue
        fl=fl_chn(r.get('移轉層次'))
        hit=door_hit(r.get('土地位置建物門牌'))
        dd=dist(*hit[:2]) if hit else None
        if dd is None or dd>1000: continue
        rent=r.get('總價元'); area=m2p(r.get('建物移轉總面積平方公尺'))
        rents.append(dict(season=s,ymd=norm(r.get('交易年月日')),addr=r.get('土地位置建物門牌'),
            floor=norm(r.get('移轉層次')),fl_no=fl,floorTotal=r.get('總樓層數'),btype=norm(r.get('建物型態')),
            room=r.get('建物現況格局-房'),hall=r.get('建物現況格局-廳'),
            rent=int(float(rent or 0)),area_p=area,geo=hit[2],dist=round(dd),remark=norm(r.get('備註'))))
print('B) 1km 內 實登租賃(有座標) n=', len(rents))
small=[x for x in rents if x['area_p'] and x['area_p']<=15 and x['fl_no'] and 1<=x['fl_no']<=5 and x['rent']>=1000]
suit=[x for x in rents if (('套房' in x['remark']+x['floor']) or (x['hall']=='0' or x['hall']=='') and x['room']=='1' and x['area_p'] and x['area_p']<=12)]
ss=sorted(x['rent'] for x in suit if x['rent']>=1000)
sm=sorted(x['rent'] for x in small)
if ss: print('   套房字樣/1房0廳小坪數 n=%d 月租中位%s 區間%s~%s' % (len(ss),ss[len(ss)//2],ss[0],ss[-1]))
if sm: print('   ≤15坪且1-5樓小宅 n=%d 月租中位%s 區間%s~%s' % (len(sm),sm[len(sm)//2],sm[0],sm[-1]))
json.dump(rents, open(D+'lvr_rent_1km.json','w'), ensure_ascii=False)
# ---- C) 591 在租套房（12-12 池，路級） ----
R5=json.load(open(D+'rent_591.json'))
# 圈內路段清單（用門牌db 1.1km 半徑路段集）
road_ok=set()
for a,b,lng,qu in db.execute("select addr,lat,lon,dist from door").fetchall():
    if b is None: continue
    if dist(b,lng)<=1100:
        m=re.match(r'^([\u4e00-\u9fa5]+?(?:路|街|道)(?:一段|二段|三段|四段)?)', norm(a))
        if m: road_ok.add(m.group(1))
print('圈內主幹道 n=%d:' % len(road_ok), sorted(road_ok))
c591=[]
for x in R5:
    road=norm(x.get('road'))
    base=re.match(r'^([\u4e00-\u9fa5]+?(?:路|街|道)(?:一段|二段|三段|四段)?)', road)
    b=base.group(1) if base else road
    if b not in road_ok: continue
    txt=norm(x.get('txt'))
    ping=x.get('ping'); rnt=x.get('rent')
    if ('套房' in txt) or (ping and ping<=12):
        c591.append(dict(addr=x.get('addr'),road=road,ping=ping,rent=rnt,txt=txt[:90]))
rs=sorted(y['rent'] for y in c591 if y.get('rent'))
print('C) 591在租(12-12池) 圈內路段 套房/小坪數 n=%d' % len(c591))
if rs: print('   月租 中位%s 區間%s~%s' % (rs[len(rs)//2],rs[0],rs[-1]))
json.dump(c591, open(D+'rent591_1km.json','w'), ensure_ascii=False)
