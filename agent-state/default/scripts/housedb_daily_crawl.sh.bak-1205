#!/bin/bash
# housedb 每日擷取（03:00，錯開 02:30 信義池）
set -u
cd "$HOME/HouseDB/proto/skills/real-estate/listing-db-pipeline/scripts" || exit 1
PYTHONPATH=. timeout 3000 python3 -m housedb \
  --db /mnt/d/h-data/housedb/houses.db \
  --data-dir /mnt/d/h-data/housedb \
  crawl --max-pages 80 --max-minutes 45 --delay 3,6 --notify all 2>&1 \
  | grep -v UserWarning | grep -v warnings.warn
# 成功時不輸出（避免每日長訊）；有錯誤關鍵字才輸出
exit 0
