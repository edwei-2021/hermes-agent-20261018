#!/usr/bin/env bash
# 1127A/housedb：等 591 冷卻結束後自動續跑回填＋1127A 監看程。
# 12-09 泛化版：冷卻截止時間動態讀 crawl_state（舊版寫死 12/09 05:40，跨日即失效）。
# 機子若關機此程消失——由 cron（每日 08:00 觸發本腳本）補位；兩層都防雙跑。
set -u
D="$(cd "$(dirname "$0")" && pwd)"
LOG=/mnt/d/h-data/housedb/backfill-union.resume.log

until_ts=$(python3 - <<'PY'
import sqlite3, datetime
try:
    c=sqlite3.connect('file:/mnt/d/h-data/housedb/houses.db?mode=ro',uri=True)
    v=c.execute("SELECT value FROM crawl_state WHERE key='cooldown_until'").fetchone()
    if not v: raise SystemExit
    t=datetime.datetime.fromisoformat(v[0])
    now=datetime.datetime.now(datetime.timezone.utc)
    print(max(0,int((t-now).timestamp()))+480)  # 冷卻結束後再留 8 分鐘缓冲
except Exception:
    print(0)
PY
)
if [ "${until_ts:-0}" -gt 0 ]; then
  echo "等待冷卻結束 $until_ts 秒後續跑 $(date '+%F %T')" >> "$LOG"
  sleep "$until_ts"
fi

if pgrep -f "[h]ousedb_union_backfill" >/dev/null; then
  echo "回填已在跑，跳過起跑 $(date '+%F %T')" >> "$LOG"
else
  echo "起跑回填 $(date '+%F %T')" >> "$LOG"
  nohup bash "$D/housedb_union_backfill.sh" >/dev/null 2>&1 &
fi

if ! pgrep -f "[r]un_1127a_watch" >/dev/null; then
  echo "起跑 1127A 監看程 $(date '+%F %T')" >> "$LOG"
  nohup bash "$HOME/Task1127A/scripts/run_1127a_watch.sh" >> /mnt/d/h-data/housedb/1127a-watch.log 2>&1 &
fi
echo "resume 完成 $(date '+%F %T')" >> "$LOG"
