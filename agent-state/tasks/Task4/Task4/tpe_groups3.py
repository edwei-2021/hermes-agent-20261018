#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 任務四 分組 v3：tpe_house_all.jsonl + dist|addr geo key
#  G1 走路到目的地<=10分 | G2 捷運合計<=10 | G3 <=20 | G4 其他(標時間)
import json, math, os
S='/home/kevin/.hermes/cache/scratch/mrt/'
t2t=json.load(open(S+'station_to_target.json'))
geo=json.load(open(S+'tpe_road_geo.json'))
stg=json.load(open(S+'station_geo.json'))
tgt=json.load(open(S+'target_geo.json'))
WALK=80.0; DET=1.3
def hav(a,b,c,d):
    R=6371000; p=math.pi/180
    h=math.sin((c-a)*p/2)**2+math.cos(a*p)*math.cos(c*p)*math.sin((d-b)*p/2)**2
    return 2*R*math.asin(math.sqrt(h))
G={1:[],2:[],3:[],4:[]}
nogeo=0
for l in open(S+'tpe_house_all.jsonl'):
    r=json.loads(l)
    g=geo.get(r['dist']+'|'+(r.get('addr') or ''))
    if not g:
        nogeo+=1; r['g']=4; r['mode']='未定位'; r['time']=None
        G[4].append(r); continue
    wd=hav(g['lat'],g['lon'],tgt['lat'],tgt['lon'])*DET/WALK
    if wd<=10:
        r['g']=1; r['time']=round(wd,1); r['mode']='走路'; G[1].append(r); continue
    best=None; nearest=None
    for stn,tt in t2t.items():
        sg=stg.get(stn)
        if not sg: continue
        dm=hav(g['lat'],g['lon'],sg['lat'],sg['lon'])*DET
        if nearest is None or dm<nearest[1]: nearest=(stn,dm)
        if dm<=1400:
            tm=dm/WALK+tt
            if best is None or tm<best[1]: best=(stn,tm,dm)
    if best:
        r['stn']=best[0].replace('捷運',''); r['time']=round(best[1],1); r['dm']=int(best[2]); r['mode']='捷運'
        G[2 if best[1]<=10 else (3 if best[1]<=20 else 4)].append(r)
    else:
        r['g']=4; r['mode']='無近站'
        if nearest: r['stn']=nearest[0].replace('捷運',''); r['dm']=int(nearest[1]); r['time']=round(nearest[1]/WALK+t2t.get(nearest[0],99),0)
        G[4].append(r)
for gk in G:
    G[gk].sort(key=lambda r:(r['time'] is None, r.get('time') or 999))
    with open(S+f'tpe_group_{gk}.jsonl','w') as f:
        for r in G[gk]: f.write(json.dumps(r,ensure_ascii=False)+'\n')
print('G1',len(G[1]),'G2',len(G[2]),'G3',len(G[3]),'G4',len(G[4]),'nogeo',nogeo)
for gk in (1,2,3):
    for r in G[gk][:4]: print('G%d'%gk, r.get('time'), r['dist'], r.get('addr'), r.get('price'), r.get('stn','-'))
