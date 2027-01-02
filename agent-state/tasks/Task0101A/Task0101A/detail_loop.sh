#!/bin/bash
# 591 詳情全量補抓循環（Ed 01-02 令：今天通通抓完）：queue=fetch_urls.csv−done
cd ~/Task0101A
PY=python3
while true; do
  while pgrep -f "fetch_details_0101a.py" >/dev/null; do sleep 60; done
  N=$(python3 - <<'EOF'
import json, csv
done=set()
try:
    for l in open('details.jsonl',encoding='utf-8'):
        try: done.add(str(json.loads(l).get('pk') or ''))
        except: pass
except FileNotFoundError: pass
n=0
try:
    with open('fetch_urls.csv',encoding='utf-8') as fh:
        for r in csv.DictReader(fh):
            if str(r['pk']) not in done: n+=1
except FileNotFoundError:
    n=-1
print(n)
EOF
)
  echo "[$(date '+%m-%d %H:%M')] 全量待抓=$N"
  [ "${N:-1}" -le 0 ] && { echo "DONE 全量清零"; break; }
  # 無時間窗：有缺口就續抓（關機自然停）；01-02 教訓：時間窗兩次誤殺循環
  timeout 14400 $PY fetch_details_0101a.py --limit 900 >> fetch_day3.log 2>&1
  echo "[$(date '+%m-%d %H:%M')] 一輪結束 rc=$?"
done
