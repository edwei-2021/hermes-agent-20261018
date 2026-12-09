#!/bin/bash
# 1127A 核心完成監看：核心四區(priority=9) pending+leased 連續兩次為 0 → 跑收尾鏈
DB=/mnt/d/h-data/housedb/houses.db
LOG=/mnt/d/h-data/housedb/1127a-watch.log
exec >>"$LOG" 2>&1
echo "=== WATCH START $(date '+%F %T') ==="
zeros=0
while true; do
  n=$(python3 -c "
import sqlite3
c=sqlite3.connect('file:$DB?mode=ro',uri=True)
print(c.execute(\"SELECT (SELECT COUNT(*) FROM crawl_queue WHERE status='pending' AND priority=9)+(SELECT COUNT(*) FROM crawl_queue WHERE status='leased' AND priority=9)\").fetchone()[0])" 2>/dev/null || echo -1)
  if [ "$n" = "0" ]; then
    zeros=$((zeros+1))
    echo "$(date '+%T') core=0 ($zeros/2)"
    [ "$zeros" -ge 2 ] && break
  else
    zeros=0
    echo "$(date '+%T') core pending=$n"
  fi
  sleep 300
done
echo "=== CORE DONE $(date '+%F %T') ==="
bash "$HOME/Task1127A/scripts/run_1127a_final.sh"
