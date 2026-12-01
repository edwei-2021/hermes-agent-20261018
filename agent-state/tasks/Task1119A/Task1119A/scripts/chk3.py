import csv, zipfile, glob, collections, os, re
CSV='/mnt/d/h-data/geo/hsz_door_1131225.csv'
c=collections.Counter()
with open(CSV, encoding='big5hkscs', errors='replace') as f:
    rd=csv.reader(f)
    hdr=next(rd)
    print('HDR', hdr[:12])
    for i,r in enumerate(rd):
        if len(r)>=3: c[(r[1],r[2])]+=1
        if i>400000: break
print(len(c))
for k,v in list(c.items())[:5]: print(k,v)
print([x for x in c if '寶山' in x[0]+x[1] or '竹東' in x[0]+x[1]])
# c檔地址前綴
zp=glob.glob('/mnt/d/h-data/lvr-cache/season/115S3.zip')[0]
pfx=collections.Counter()
with zipfile.ZipFile(zp) as zz:
    n=[x for x in zz.namelist() if x.endswith('j_lvr_land_c.csv')][0]
    with zz.open(n) as f:
        rd=csv.DictReader((l.decode('utf-8-sig',errors='replace') for l in f))
        for r in rd:
            a=r.get('土地位置建物門牌') or ''
            m=re.match(r'^([\u4e00-\u9fa5]{3,8}(?:鄉|鎮|市))', a)
            if m: pfx[m.group(1)]+=1
print(pfx.most_common(10))
