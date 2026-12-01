import json, os, collections
D=os.path.expanduser('~/Task1119A/data')
lv=json.load(open(D+'/lvr_baoshan.json'))
land=[r for r in lv['sale'] if r['標的']=='土地']
sec=collections.Counter()
for r in land:
    a=r['地址']
    import re
    m=re.match(r'^[\u4e00-\u9fa5]{1,4}段', a)
    sec[m.group(0) if m else a[:8]]+=1
print('純土地筆數', len(land))
print(sec.most_common(12))
# 大崎/愛迪生一帶段名候選：看單價與編定
for r in land:
    if r['地址'].startswith(('大崎段','雙溪段','園區段','雙高段')) and float(r['土地㎡'] or 0)>200:
        try: up=float(r['單價'])*3.305785/10000
        except: up=None
        print(r['日'], r['地址'][:22], r['土地㎡'], r['總價'], (round(up,2) if up else None), r['非都分區'], r['非都編定'], r['都會分區'][:22], r['案號'][:20])
