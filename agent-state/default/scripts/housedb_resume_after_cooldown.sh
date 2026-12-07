#!/usr/bin/env bash
# 1127A：等 591 冷卻（12/08 08:49）結束後自動續跑。防雙跑；機子若關機則此程消失，明早對話時手動補。
LOG=/mnt/d/h-data/housedb/backfill-union.resume.log
d="$(cd "$(dirname "$0")" && pwd)"
target=$(date -d "2026-12-08 08:50" +%s)
now=$(date +%s)
if [ "$now" -lt "$target" ]; then
  echo "等待冷卻結束 $(( (target-now)/3600 )) 小時後續跑 $(date '+%F %T')" >> "$LOG"
  sleep $((target-now))
fi
if pgrep -f "[h]ousedb_union_backfill" >/dev/null; then echo "已在跑，跳過" >> "$LOG"; exit 0; fi
echo "起跑 $(date '+%F %T')" >> "$LOG"
bash "$d/housedb_union_backfill.sh"
