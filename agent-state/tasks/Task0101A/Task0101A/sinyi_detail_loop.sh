#!/bin/bash
# 0101A 信義詳情外層循環：腳本 break（額度/空殼）→ 退避重啟，直到待抓=0
cd ~/Task0101A
LOG=~/Task0101A/fetch_sinyi_detail.log
while true; do
  # 待抓數（座標≤2000m 未抓）
  PENDING=$(python3 - <<'EOF'
import json, math
from pathlib import Path
T=Path.home()/'Task0101A'
done=set()
for p in T.glob('sinyi_details*.jsonl'):
    for l in open(p,encoding='utf-8'):
        try: done.add(str(json.loads(l)['pk']))
        except: pass
CLAT,CLON=22.998963,120.217171
def hav(a,b,x,y):
    p=math.pi/180
    return 2*6371000*math.asin(math.sqrt(math.sin((x-a)*p/2)**2+math.cos(a*p)*math.cos(x*p)*math.sin((y-b)*p/2)**2))
n=0
for l in open(T/'sinyi_list.jsonl',encoding='utf-8'):
    r=json.loads(l)
    hn=str(r.get('houseNo') or '')
    if not hn or hn in done or not r.get('latitude'): continue
    if hav(CLAT,CLON,float(r['latitude']),float(r['longitude']))<=2000: n+=1
print(n)
EOF
)
  echo "[$(date '+%m-%d %H:%M')] queue=$PENDING" >> "$LOG"
  if [ "$PENDING" -eq 0 ]; then echo "[$(date '+%m-%d %H:%M')] ALL DONE" >> "$LOG"; break; fi
  # 01-02 加速：雙分片並行（桶 rate 12/min 封頂，雙腿填滿 gap 空窗）
  SHARD=0/2 timeout 3600 python3 fetch_sinyi_details_0101a.py >> "$LOG" 2>&1 &
  P0=$!
  SHARD=1/2 timeout 3600 python3 fetch_sinyi_details_0101a.py >> "$LOG" 2>&1 &
  P1=$!
  wait $P0 $P1
  rc=$?
  if grep -q "daily_budget" <<< "$(tail -5 $LOG)"; then
    sleep 60; continue   # 等看門狗重撥開新帳
  fi
  sleep 10
done
