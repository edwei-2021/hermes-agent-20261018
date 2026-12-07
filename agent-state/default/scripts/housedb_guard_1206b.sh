#!/bin/bash
# 1206B 配套：回填於 00:25 起自動收尾（Ed 規則：排程結束尽量 0:30 前）。
# 只停「今晚這輪」：殺母脚本＋工作程，標記 aborted、leased 回 pending、清鎖。
# 已入庫頁面逐頁 commit 不受影響；續跑=重新 bash ~/.hermes/scripts/housedb_union_backfill.sh
LOG=/mnt/d/h-data/housedb/backfill-union.log
while true; do
  h=$(date +%H); m=$(date +%M); v=$((10#$h*60+10#$m))
  # 收尾窗＝00:25–09:59（含跨過 01:00 的補停）；夜間啟動時（20 點後）v>599 不触发
  if [ "$v" -ge 25 ] && [ "$v" -le 599 ]; then break; fi
  sleep 30
done
echo "1206B guard: stop backfill $(date '+%F %T')" >> "$LOG"
P=$(pgrep -f "[b]ash /home/kevin/.hermes/scripts/housedb_union_backfill.sh")
[ -n "$P" ] && kill -TERM $P
for pid in $(pgrep -f "crawl --max-pages 20000"); do kill -INT "$pid" 2>/dev/null; done
sleep 20
for pid in $(pgrep -f "crawl --max-pages 20000"); do kill -9 "$pid" 2>/dev/null; done
rm -f /mnt/d/h-data/housedb/houses.db.crawl.lock*
python3 - <<'EOF'
import sqlite3
c = sqlite3.connect('/mnt/d/h-data/housedb/houses.db', timeout=240)
c.execute("UPDATE crawl_run SET status='aborted', finished_at=strftime('%Y-%m-%dT%H:%M:%S+00:00','now') WHERE status='running'")
n = c.execute("UPDATE crawl_queue SET status='pending' WHERE status='leased'").rowcount
c.commit()
pend = c.execute("SELECT COUNT(*) FROM crawl_queue WHERE status='pending'").fetchone()[0]
core = c.execute("SELECT COUNT(*) FROM crawl_queue WHERE status='pending' AND priority=9").fetchone()[0]
print(f'leased回pending: {n} | 全池剩 {pend} | 核心剩 {core}')
EOF
echo "BACKFILL_UNION_PAUSED_1206B $(date '+%F %T')" >> "$LOG"
