#!/bin/bash
# 5A∪1127A 聯集池回填（Ed 2026-12-06）。佇列清空或 40 輪（~36h）後結束。
# 節奏與每日 cron 相同（delay 3,6；headless；含照片封面）。
set -u
cd "$HOME/HouseDB/proto/skills/real-estate/listing-db-pipeline/scripts" || exit 1
DB=/mnt/d/h-data/housedb/houses.db
LOG=/mnt/d/h-data/housedb/backfill-union.log
echo "=== backfill start $(date '+%F %T') ===" >> "$LOG"
for round in $(seq 1 40); do
  # 核心四區（大安5/信義7/中山3/松山4）＋信義核心先入庫：priority 9
  python3 - "$DB" <<'PY' >> "$LOG" 2>&1
import sqlite3, sys
conn = sqlite3.connect(sys.argv[1])
conn.execute("""
UPDATE crawl_queue SET priority = 9
WHERE status='pending' AND priority < 9 AND (
  seed_id IN (SELECT id FROM crawl_seed
              WHERE note LIKE '聯集591%sec3' OR note LIKE '聯集591%sec4'
                 OR note LIKE '聯集591%sec5' OR note LIKE '聯集591%sec7')
  OR seed_id IN (SELECT id FROM crawl_seed
              WHERE note IN ('信義买房 大安區','信義买房 信義區')))
""")
conn.commit()
PY
  # 注意：expand_seeds 不在 max-minutes 預算內（首轮展開 52 種子可達數小時），
  # timeout 須為硬上限而非時間表，改 12h（須＞expand＋max-minutes 總和）。
  PYTHONPATH=. timeout 43200 python3 -m housedb \
    --db "$DB" --data-dir /mnt/d/h-data/housedb \
    crawl --max-pages 20000 --max-minutes 300 --delay 3,6 2>&1 \
    | grep -v UserWarning | grep -v warnings.warn >> "$LOG"
  pend=$(python3 -c "
import sqlite3; c=sqlite3.connect('$DB')
print(c.execute(\"SELECT COUNT(*) FROM crawl_queue WHERE status='pending'\").fetchone()[0])")
  echo "round $round 剩 pending $pend ($(date '+%F %T'))" >> "$LOG"
  [ "$pend" -eq 0 ] && break
  sleep 30
done
echo "BACKFILL_UNION_DONE $(date '+%F %T')" >> "$LOG"
