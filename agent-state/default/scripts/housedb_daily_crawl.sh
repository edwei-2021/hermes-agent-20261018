#!/bin/bash
# housedb 每日擷取（cron 15:00 實值；錯開 09:49 回填與 02:30 信義池）
# 12-10（Ed 批准，591-429 後修正）：delay 3,6→5,9；起跑前讓路 scanloop（P1）。
set -u
if ! bash "$HOME/.hermes/scripts/scanloop_wait_idle.sh" 1200; then
  echo "掃描循環/回填仍在跑，今日擷取讓路跳過 $(date '+%F %T')"
  exit 0
fi
cd "$HOME/HouseDB/proto/skills/real-estate/listing-db-pipeline/scripts" || exit 1
# 12-12 教訓：PATH python3 會在多套 install env venv 飄移，缺 playwright 會整批崩
HB_PY=python3
if ! python3 -c "import playwright" 2>/dev/null; then
  for v in "$HOME"/.hermes/installs/*/environments/*/venv/bin/python3; do
    if [ -x "$v" ] && "$v" -c "import playwright" 2>/dev/null; then HB_PY="$v"; break; fi
  done
fi
PYTHONPATH=. timeout 3000 "$HB_PY" -m housedb \
  --db /mnt/d/h-data/housedb/houses.db \
  --data-dir /mnt/d/h-data/housedb \
  crawl --max-pages 80 --max-minutes 45 --delay 5,9 --notify all 2>&1 \
  | grep -v UserWarning | grep -v warnings.warn
# 實登季池（12-13 上線）：冪等匯入（新季落地自動更新）＋增量配對。
# 需 pyproj；HB_PY 挑到的 venv 缺 pyproj 會明確報錯（單源紀律，不降級）。
PYTHONPATH=. timeout 900 "$HB_PY" -m housedb --db /mnt/d/h-data/housedb/houses.db \
  txn import --city a 2>&1 | tail -1
PYTHONPATH=. timeout 1800 "$HB_PY" -m housedb --db /mnt/d/h-data/housedb/houses.db \
  txn match 2>&1 | tail -1
# 成功時不輸出（避免每日長訊）；有錯誤關鍵字才輸出
exit 0
