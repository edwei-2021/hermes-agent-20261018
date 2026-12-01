# 任務5A-4：以 合江街55巷31號 門牌座標為中心，抽 300m 內全部門牌（台北市門牌庫 TM2）
import csv, math, unicodedata, json
def N(s): return unicodedata.normalize('NFKC',(s or '')).replace(' ','')
def num(s):
    m=''.join(ch for ch in N(s) if ch.isdigit())
    return int(m) if m else None
rows=[]
with open('/mnt/d/h-data/geo/tpe_door_202611.csv',encoding='utf-8-sig',errors='replace') as f:
    r=csv.reader(f); next(r)
    for row in r:
        if N(row[4])=='合江街' and N(row[6])=='55巷' and N(row[7])=='':
            hao=N(row[8])
            if '之' in hao or len(hao.replace('號',''))>3: continue
            if not hao.endswith('號'): continue
            base=hao[:-1]
            if not base.isdigit(): continue
            try: e=float(row[9]); n=float(row[10])
            except: continue
            rows.append((int(base), hao, e, n, N(row[2]), N(row[3])))
rows=sorted(set(rows))
print('合江街55巷 門牌(去樓層):', len(rows))
tgt=[x for x in rows if x[1]=='31號']
print('31號:', tgt)
cx,cy=tgt[0][2], tgt[0][3]
def dist(a,b,cc,dd): return math.hypot(a-cc,b-dd)
near=[x for x in rows if dist(x[2],x[3],cx,cy)<=300]
print('300m內巷內門牌號:', sorted(near[0][1] for n_ in [0] for near in [near] for x in [x]) if False else [x[1] for x in near])
# 也列出巷內最遠端，確認整巷長度
far=max(rows,key=lambda x: dist(x[2],x[3],cx,cy))
print('巷內最遠:', far[1], round(dist(far[2],far[3],cx,cy)),'m')
json.dump({'center':[cx,cy],'road':'合江街','lane':'55巷','lane_rows':rows,'near300':[x[1] for x in near]},
          open('/home/kevin/Task5/data/t5a4/lane55.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
