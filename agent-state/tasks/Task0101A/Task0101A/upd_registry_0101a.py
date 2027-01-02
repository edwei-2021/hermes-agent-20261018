#!/usr/bin/env python3
# 0101A 登記簿更新——務必在 gen_report_1127a.py 之後跑（報告先讀舊簿做歷期比對）
import json, shutil
from pathlib import Path
T = Path.home() / 'Task0101A'
today = Path(T/'registry_0101a.json').stat().st_mtime
bak = T/'registry_0101a.bak-prev.json'
rows = json.load(open(T/'final_rows.json', encoding='utf-8'))
b = json.load(open(T/'buckets.json', encoding='utf-8'))
reg = {}
for r in rows:
    reg[str(r['pk'])] = {'price_wan': r.get('price_wan'), 'status': '主軸'}
for k in ('b座標待確認', 'c待補資料'):
    for x in b.get(k, []):
        reg.setdefault(str(x['pk']), {'price_wan': x.get('price_wan'), 'status': '待查證'})
shutil.copy(T/'registry_0101a.json', bak)
json.dump(reg, open(T/'registry_0101a.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('登記簿更新：', sum(1 for v in reg.values() if v['status'] == '主軸'), '主軸 ＋',
      sum(1 for v in reg.values() if v['status'] == '待查證'), '待查證（覆寫前副本 registry_0101a.bak-prev.json）')
