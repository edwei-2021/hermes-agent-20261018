#!/bin/bash
# 1127A 最終版守門：核心四區佇列清乾後才跑收尾鏈（一日只送一次）
set -u
DATE=$(date +%F)
MARK="$HOME/Task1127A/data/final_sent_$DATE.flag"
if [ -f "$MARK" ]; then echo "已送過 $DATE，跳過"; exit 0; fi
CNT=$(python3 - <<'PY'
import sqlite3
c=sqlite3.connect('file:/mnt/d/h-data/housedb/houses.db?mode=ro',uri=True)
print(c.execute("SELECT COUNT(*) FROM crawl_queue WHERE priority=9 AND status IN ('pending','failed')").fetchone()[0])
PY
)
echo "core4 待掃(pending+failed)=$CNT @ $(date '+%F %T')"
if [ "${CNT:-99999}" -gt 80 ]; then exit 0; fi
bash "$HOME/Task1127A/scripts/run_1127a_final.sh"
if grep -q "1127A_FINAL_SENT $DATE" /mnt/d/h-data/housedb/1127a-final.log; then
  touch "$MARK"
  echo "1127A 最終版已投遞 $DATE"
else
  echo "!! 收尾鏈跑了但日志無 FINAL_SENT，請人工查 /mnt/d/h-data/housedb/1127a-final.log"
fi
