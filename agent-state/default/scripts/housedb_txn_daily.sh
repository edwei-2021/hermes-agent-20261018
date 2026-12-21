#!/bin/bash
# 實價登錄專用每日匯入（Ed 2026-12-16 指令：暫停所有站點蒐集、只留實價登錄）
# 只跑 txn import（政府實登季檔，冪等、新檔落地才增量）；不碰任何售租網站。
# 註：txn match 與下架(gone)偵測依附掛牌爬蟲，蒐集恢復後由 housedb_daily_crawl.sh 續跑。
set -u
HB_PY=python3
if ! python3 -c "import playwright" 2>/dev/null; then
  for c in "$HOME/.hermes/hermes-agent/venv/bin/python3" "$(ls -d "$HOME/.hermes/hermes-agent/venv"* 2>/dev/null | head -1)/bin/python3"; do
    if [ -x "$c" ] && "$c" -c "import playwright" 2>/dev/null; then HB_PY="$c"; break; fi
  done
fi
cd "$HOME/HouseDB/proto/skills/real-estate/listing-db-pipeline/scripts" || exit 1
PYTHONPATH=. timeout 900 "$HB_PY" -m housedb --db /mnt/d/h-data/housedb/houses.db txn import --city a 2>&1 | tail -1
exit 0
