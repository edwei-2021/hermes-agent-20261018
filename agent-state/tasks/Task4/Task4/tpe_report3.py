#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 任務四報告：四組表格 → ~/HousePurchase/任務四-內湖西康里-待售房屋分組-2026-10-31.md
import json, collections, os
S='/home/kevin/.hermes/cache/scratch/mrt/'
OUT=os.path.expanduser('~/Task4/任務四-內湖西康里-待售房屋分組-2026-10-31.md')
def load(g):
    return [json.loads(l) for l in open(S+f'tpe_group_{g}.jsonl')]
def fmt_row(i,r):
    age=r.get('age'); age='' if age in (None,'') else f'{age}年'
    t=r.get('time'); t='—' if t is None else f'{t:g}分'
    mode=r.get('mode','')
    stn=r.get('stn','')
    way=mode if mode in ('走路','未定位') else (f'捷運{stn}' if stn else mode)
    price=r.get('price') or ''
    ping=r.get('ping') or ''
    return f"| {i} | {r['dist']} | {r.get('addr') or '（無地址）'} | {r.get('shape') or ''} | {r.get('room') or ''} | {age} | {r.get('floor') or ''} | {price} | {ping} | {t} | {way} | [591]({r['url']}) |"
def table(rows):
    head=('| # | 行政區 | 地段(路段巷) | 型態 | 格局 | 屋齡 | 樓層 | 總價(萬) | 單價(萬/坪) | 預估時間 | 方式 | 連結 |\n'
          '|---|---|---|---|---|---|---|---|---|---|---|---|\n')
    return head+''.join(fmt_row(i,r) for i,r in enumerate(rows,1))
def summarize(rows):
    c=collections.Counter(r['dist'] for r in rows)
    return '、'.join(f'{k}{v}' for k,v in c.most_common())
G={g:load(g) for g in (1,2,3,4)}
L=[]
L.append('# 任務四：內湖區西康里周邊 待售房屋 四組分級（2026-10-31）')
L.append('')
L.append('**目標地址**：臺北市內湖區西康里內湖路一段91巷15號')
L.append('')
L.append('**資料來源**：591 待售房屋（2026-10-30~31 掃描，大台北 8+4 行政區，共 14,342 件待售住宅）')
L.append('')
L.append('**分組標準**：')
L.append('- 第1組：走路 ≤10 分鐘直接到目的地（不用捷運）')
L.append('- 第2組：走路到捷運站＋乘車＋走路，合計 ≤10 分鐘')
L.append('- 第3組：合計 ≤20 分鐘')
L.append('- 第4組：其餘待售房屋，標出大概時間（最近站 走路+乘車 估計）')
L.append('')
L.append('**時間估計方式**：步行 80 m/分、道路繞路係數 1.3、站內+候車 2 分、乘車時間以 OSRM 捷運路網預計算。地段座標採 591 刊登之路段巷級地址地理編碼（OpenStreetMap/Photon），同巷內以巷口為代表點，誤差約 ±2~3 分鐘。')
L.append('')
L.append(f"## 總覽\n| 組別 | 件數 |\n|---|---|\n| 第1組 走路≤10分 | {len(G[1])} |\n| 第2組 捷運合計≤10分 | {len(G[2])} |\n| 第3組 捷運合計≤20分 | {len(G[3])} |\n| 第4組 其他 | {len(G[4])} |")
L.append('')
L.append(f'---\n\n## 第1組：走路 ≤10 分鐘到目的地（{len(G[1])} 件）\n')
L.append('分布：'+summarize(G[1])+'\n')
L.append(table(G[1]))
L.append(f'\n---\n\n## 第2組：捷運合計 ≤10 分鐘（{len(G[2])} 件）\n')
L.append('分布：'+summarize(G[2])+'\n')
L.append(table(G[2]))
L.append(f'\n---\n\n## 第3組：捷運合計 ≤20 分鐘（{len(G[3])} 件）\n')
L.append('分布：'+summarize(G[3])+'\n')
L.append(table(G[3]))
L.append(f'\n---\n\n## 第4組：其他待售房屋（{len(G[4])} 件，依大概時間排序）\n')
L.append('分布：'+summarize(G[4])+'\n')
L.append('（含「未定位」= 591 未提供可解析地段者，時間欄為 —）\n')
L.append(table(G[4]))
L.append('\n---\n※ 西康站（文湖線，位於目的地旁）因開放資料源（OSM/Wikidata/Nominatim）無座標，未列入轉乘站；周邊物件已以「走路」分組涵蓋。\n※ 站點乘車時間：劍南路8.7、西湖9.0、港墘13.0、大直13.3、文德14.6、內湖16.3、松山機場16.6、大湖公園17.9、中山國中19.8 分。\n')
open(OUT,'w').write('\n'.join(L))
print('WROTE',OUT,os.path.getsize(OUT),'bytes')
print({g:len(G[g]) for g in (1,2,3,4)})
