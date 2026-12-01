#!/usr/bin/env python3
# 實價登錄比對：對 20 個標的各找附近性質相近 10 筆，比較單價
import csv, json, glob, os, re, statistics, collections
PSM=3.3057855  # 1 ping = 3.3057855 m2
CSVDIR=os.path.expanduser('~/.hermes/cache/lvr/csv')

def load_csv(path):
    for enc in ('utf-8-sig','big5hkscs','big5'):
        try:
            with open(path, encoding=enc) as f:
                r=list(csv.DictReader(f))
            if r: return r
        except (UnicodeDecodeError, KeyError):
            continue
    return []

bld=[]; land=[]
for q in sorted(glob.glob(CSVDIR+'/*/')):
    for f in glob.glob(q+'**/*建物*.csv', recursive=True):
        for r in load_csv(f):
            if r.get('現況區')=='高雄市' or r.get('鄉鎮市區','').startswith('高雄市'): bld.append(r)
    for f in glob.glob(q+'**/*土地*.csv', recursive=True):
        for r in load_csv(f):
            if r.get('現況區')=='高雄市' or r.get('鄉鎮市區','').startswith('高雄市'): land.append(r)
print("KS building rows:", len(bld), "land rows:", len(land))
if bld: print("BLD cols:", list(bld[0].keys()))
if land: print("LAND cols:", list(land[0].keys()))
json.dump(bld[:2], open('/home/kevin/.hermes/cache/scratch/lvr_sample_bld.json','w'), ensure_ascii=False, indent=1)
json.dump(land[:2], open('/home/kevin/.hermes/cache/scratch/lvr_sample_land.json','w'), ensure_ascii=False, indent=1)
