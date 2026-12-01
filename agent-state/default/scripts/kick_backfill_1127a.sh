#!/bin/bash
# 1127A 591售明細離峰回填（限流時段外單次補抓；stdout 有內容才投遞）
cd /home/kevin/Task1127A/scripts
OUT=$(/home/kevin/.hermes/installs/5871dde52aa74c7f/environments/c2e8246c8d4643b8b143536df9421bfa/venv/bin/python3.14 backfill_1127a_det.py 2>&1)
echo "[$(date '+%m-%d %H:%M')] $OUT" >> /home/kevin/Task1127A/data/log_backfill.txt
LINE=$(echo "$OUT" | grep '^回填完成')
[ -z "$LINE" ] && { echo "1127A明細回填異常，見 data/log_backfill.txt"; exit 0; }
N=$(echo "$LINE" | sed 's/.*明細 +\([0-9]*\).*/\1/')
if [ "$N" = "0" ] && echo "$LINE" | grep -q "仍缺 0"; then exit 0; fi
echo "1127A 591售明細離峰回填：$LINE"
