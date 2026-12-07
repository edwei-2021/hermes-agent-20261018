#!/usr/bin/env bash
# 1127A：591 冷卻(02:27)結束後以安全速度續跑（12-06 Ed：≥800頁/h、勿觸發攔截）
d="$(cd "$(dirname "$0")" && pwd)"
if pgrep -f "[h]ousedb_union_backfill" >/dev/null; then echo "已在跑，跳過雙跑"; exit 0; fi
nohup bash "$d/housedb_union_backfill.sh" >> /mnt/d/h-data/housedb/backfill-union.resume0230.log 2>&1 &
echo "resumed pid=$!"
