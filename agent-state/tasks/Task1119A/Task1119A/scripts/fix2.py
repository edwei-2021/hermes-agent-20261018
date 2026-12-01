# 重建門牌池(寶山+竹東) + 租賃月租計算
import csv, re, json, os, unicodedata, zipfile, glob, calendar
from datetime import date
CSV='/mnt/d/h-data/geo/hsz_door_1131225.csv'
from pyproj import Transformer
T=Transformer.from_crs("EPSG:3826","EPSG:4326",always_xy=True)
def nk(s):
    s=unicodedata.normalize('NFKC',(s or '').strip())
    return s.replace('I-','號').replace('G-','巷')
base={}
with open(CSV, encoding='big5hkscs', errors='replace') as f:
    rd=csv.reader(f)
    for r in rd:
        if len(r)<11: continue
        tow=r[1] or ''
        if tow not in ('1000410','1000402'): continue
        road=nk(r[4]); lan=nk(r[6]); nong=nk(r[7]); hao=nk(r[8])
        if not road: continue
        m=re.match(r'^(\d+(?:之\d+)?)', hao)
        if not m: continue
        try: x,y=float(r[9]),float(r[10])
        except: continue
        if not (0<x<500000 and 0<y<3000000): continue
        try: lat,lng=T.transform(x,y)
        except: continue
        key='|'.join((road,lan,nong,m.group(1)))
        if key not in base: base[key]=(round(lng,7),round(lat,7))
D=os.path.expanduser('~/Task1119A/data')
json.dump(base, open(D+'/door2.json','w'), ensure_ascii=False)
print('door2 n=', len(base))
# 租賃月租
rp=json.load(open(D+'/lvr_baoshan_rent.json'))
rows=[]
def roc(s):
    s=(s or '').strip()
    m=re.match(r'^(\d{3})年(\d{1,2})月(\d{1,2})日', s)
    if m: return date(int(m.group(1))+1911,int(m.group(2)),int(m.group(3)))
    m=re.match(r'^(\d{3})(\d{2})(\d{2})$', s)
    if m: return date(int(m.group(1))+1911,int(m.group(2)),int(m.group(3)))
    return None
zp=glob.glob('/mnt/d/h-data/lvr-cache/season/*.zip')
import zipfile, csv as csvm
for p in zp:
    season=os.path.basename(p).split('.')[0]
    if not re.match(r'^11[345]S\d$', season): continue
    with zipfile.ZipFile(p) as zz:
        ns=[n for n in zz.namelist() if n.endswith('j_lvr_land_c.csv')]
        if not ns: continue
        with zz.open(ns[0]) as f:
            rd=csvm.DictReader((l.decode('utf-8-sig',errors='replace') for l in f))
            for r in rd:
                addr=r.get('土地位置建物門牌') or ''
                if not (addr.startswith('新竹縣寶山鄉') or addr.startswith('新竹縣竹東鎮')): continue
                tot=r.get('總額元') or '0'
                pr=r.get('租賃期間') or ''
                m=re.search(r'自?(\d{3}年\d{1,2}月\d{1,2}日)至(\d{3}年\d{1,2}月\d{1,2}日)', pr.replace(' ',''))
                mon=None
                if m:
                    d1,d2=roc(m.group(1)),roc(m.group(2))
                    if d1 and d2: mon=max(1,round((d2-d1).days/30.44))
                rent_m=round(float(tot)/mon) if (mon and float(tot or 0)>0) else None
                rows.append({'季':season,'地址':addr,'總額':tot,'月租':rent_m,'期間':pr[:44],
                    '建物㎡':r.get('建物總面積平方公尺',''),'土地㎡':r.get('土地面積平方公尺',''),
                    '日':r.get('租賃年月日',''),'型態':r.get('建物型態',''),'總層':r.get('總樓層數',''),
                    '層':r.get('租賃層次',''),'完成':r.get('建築完成年月',''),'非都':r.get('非都市土地使用分區',''),
                    '編':r.get('非都市土地使用編定',''),'出租型態':r.get('出租型態',''),'備註':(r.get('備註') or '')[:40],'案號':r.get('編號','')})
json.dump(rows, open(D+'/lvr_rent2.json','w'), ensure_ascii=False)
print('rent rows(寶山+竹東)', len(rows))
import collections
print('寶山', sum(1 for r in rows if '寶山鄉' in r['地址']), '竹東', sum(1 for r in rows if '竹東市' in r['地址']))
print(collections.Counter(r['型態'] for r in rows).most_common(8))
