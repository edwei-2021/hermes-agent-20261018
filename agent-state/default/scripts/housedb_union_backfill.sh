#!/bin/bash
# 5A∪1127A 聯集池回填 — 3 工作程併行版（Ed 2026-12-06 指令：每小時至少 1200 頁）。
# 併行安全：pick_next(claim=True) 條件 UPDATE 原子認領＋認領立即 commit；
# 每程 HOUSEDB_WORKER=N 各持自己的鎖檔（housedb/crawl.py 12-06 改造）。
# 節奏：延遲 1,2 秒/頁 × 3 程 ≈ 1200–1500 頁/時（含 SPA 渲染）。佇列清空或 40 輪後結束。
set -u
cd "$HOME/HouseDB/proto/skills/real-estate/listing-db-pipeline/scripts" || exit 1
DB=/mnt/d/h-data/housedb/houses.db
LOG=/mnt/d/h-data/housedb/backfill-union.log
WORKERS=4
echo "=== backfill(parallel x$WORKERS) start $(date '+%F %T') ===" >> "$LOG"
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
  # expand_seeds 不在 max-minutes 預算內；timeout 為硬上限（12h）。
  t0=$(date +%s)
  for w in $(seq 1 "$WORKERS"); do
    HOUSEDB_WORKER=$w HOUSEDB_BUSY_TIMEOUT=600000 PYTHONPATH=. timeout 43200 python3 -m housedb \
      --db "$DB" --data-dir /mnt/d/h-data/housedb \
      crawl --max-pages 20000 --max-minutes 300 --delay 2,3 \
      >> "/mnt/d/h-data/housedb/backfill-union.w$w.log" 2>&1 &
    sleep 20   # 錯峰啟動：開機即 4 Chromium 同 launch 會把 playwright driver 打掛（12-07 實測 Connection closed while reading from the driver）
  done
  wait
  dur=$(( $(date +%s) - t0 ))
  pend=$(python3 -c "
import sqlite3; c=sqlite3.connect('$DB')
print(c.execute(\"SELECT COUNT(*) FROM crawl_queue WHERE status='pending'\").fetchone()[0])")
  echo "round $round 剩 pending $pend ($(date '+%F %T')) 用時 ${dur}s" >> "$LOG"
  [ "$pend" -eq 0 ] && break
  # 短輪分類（12-09 修正）：以前 <120s 一律當崩壞 sleep 600，但「佇列全部未到期」
  # 的空轉（退避風暴/冷卻）會被誤判無限重睡。現行：短輪但仍有 pending → 先當空轉/冷卻，
  # 短睡 2 分鐘速查；連續 3 次短輪才升格崩壞斷路器 sleep 600。
  if [ "$dur" -lt 120 ]; then
    short=$(( ${short:-0} + 1 ))
    if [ "$short" -ge 3 ]; then
      echo "連續 $short 次短輪 — crash circuit-breaker, sleep 600" >> "$LOG"
      sleep 600; short=0
    else
      echo "短輪 ${dur}s（idle? pend=$pend，連續 $short 次）— sleep 120" >> "$LOG"
      sleep 120
    fi
  else
    short=0; sleep 10
  fi
done
echo "BACKFILL_UNION_DONE $(date '+%F %T')" >> "$LOG"
