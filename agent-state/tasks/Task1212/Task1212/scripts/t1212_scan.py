#!/usr/bin/env python3
# 任務1212 重掃（正典，12-13 依 12-12 實測參數重寫）
# 中心 24.820798,120.975245＝新竹市北區光田里水田街206巷47號
#   （OSM addr 節點＋107村里界＋實價路段三重疊合；kumi mirror overpass 曾驗證）
# bff: regionid=4=新竹市全（東/北/香山），data.house_list 分頁；座標需逐筆詳情
import json, time, random, urllib.request, urllib.parse, math, os, sys
D=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/data/'
os.makedirs(D, exist_ok=True)
C=(24.820798,120.975245)
H={'User-Agent':'Mozilla/5.0','Referer':'https://sale.591.com.tw/','Accept':'application/json'}
# 1km 圓涵蓋路段关键字（北區全部＋東區西緣＋香山北緣寧多勿漏）
KW=['水田','水東','南田','中雅','光田','建新','華南','成功','光復','忠孝','舊港','臨湖','文華','南寮','鰲峰','海濱','溪洲','載賢','載勝','自強','榮光','建華','海天','華東','東園','港南','港明','南興','南大','光復路','中華路一段','中山路','中正路','東門','金華','仁化','仁愛街','愛國','科學園','科技','前进','前進','永華','正義','新興','東林','東門街','食品路','食品','華興','大輪','華南街','甲山路','介壽','路利','源路','湳雅','水天','田街','東橋','鐵道路','吉羊路','前城','北門街','西門街','南門街','中央路','民權路','民生','民族','中正路一段','東大路一段']
KW=sorted(set(KW))
def dist(lat,lng):
    R=6371000;p1,p2=math.radians(C[0]),math.radians(lat);dp=p2-p1;dl=math.radians(lng-C[1])
    x=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(x))
def get(u,tries=4):
    for t in range(tries):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=25).read())
        except Exception:
            if t==tries-1: return None
            time.sleep(2+3*t+random.random())
def fl(t):
    t=str(t or '')
    if '地' in t: return -1
    x=t.split('樓')[0].strip()
    try: return int(x)
    except: return None
# 1) 全列表分頁
allh={}
off=1; tot=None
while True:
    p={'shType':'list','regionid':4,'type':'2','category':'1','sort':'1','firstRow':str(off),'lastRow':str(off+29)}
    d=get('https://bff-house.591.com.tw/v1/web/sale/list?'+urllib.parse.urlencode(p))
    if not d or 'data' not in d: break
    dd=d['data']; tot=int(tot or dd.get("total") or 0)
    arr=dd.get('house_list') or []
    for x in arr:
        if x.get('type')==8: continue   # 排除預售/新成屋建案廣告
        allh[str(x['houseid'])]=x
    off+=30
    if off>tot or not arr: break
    if off%600==1: print('list progress', off, '/', tot, flush=True)
    time.sleep(0.35+random.random()*0.3)
print('列表全新竹市(除type8):', len(allh), 'declared total', tot, flush=True)
json.dump(allh, open(D+'list_all.json','w'), ensure_ascii=False)
# 2) 路段關鍵字預篩
cands={k:v for k,v in allh.items() if any(w in (v.get('street_name') or '')+(v.get('title') or '') for w in KW)}
print('關鍵字候選:', len(cands), flush=True)
# 3) 詳情補座標→1km+1-5樓
detail={}
for i,(cd,x) in enumerate(sorted(cands.items())):
    j=get(f'https://bff-house.591.com.tw/v1/web/sale/detail?id={cd}')
    w=(j or {}).get('model',{}).get('saleHouse',{}) or {}
    if not w: continue
    ad=(w.get('address') or '').replace('『','').replace('』','')
    la=(w.get('map') or {}).get('lat') or w.get('latitude')
    ln=(w.get('map') or {}).get('lng') or w.get('longitude')
    ft=w.get('floorTotal'); f=w.get('floor')
    d_=round(dist(float(la),float(ln)),1) if la and ln else None
    detail[cd]=dict(title=w.get('buildTitle'),addr=ad,price=w.get('price'),unit=w.get('perPrice'),
        buildArea=w.get('buildAreaComplete') or w.get('buildArea'),floorTotal=ft,floor=f,
        room=w.get('room'),hall=w.get('hall'),bath=w.get('bathroomNum'),
        lat=la,lng=ln,dist=d_,
        tags=','.join(t.get('name','') for t in (w.get('tag') or [])[:14]))
    if i%40==0: print('detail', i, len(cands), flush=True)
    time.sleep(0.9+random.random()*0.5)
json.dump(detail, open(D+'detail_all.json','w'), ensure_ascii=False)
inr={k:v for k,v in detail.items() if v['dist'] is not None and v['dist']<=1000 and fl(v['floor']) is not None and 1<=fl(v['floor'])<=5}
json.dump(inr, open(D+'sale_raw.json','w'), ensure_ascii=False)
print('1km內 1-5樓 銷售:', len(inr), flush=True)
