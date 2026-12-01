#!/usr/bin/env bash
# 任務2 城市子任務：一個城市跑完整管線（第二任務(城市)）。用法: auction_city_run.sh 高雄市
set -u
CITY="${1:?用法: auction_city_run.sh 城市(例: 高雄市)}"
S="$HOME/.hermes/scripts"
echo "=== 第二任務($CITY) start $(date +%F' '%T)"
for step in auction_list_update auction_rights_scan; do
  echo "--- $step $CITY"
  python3 "$S/$step.py" "$CITY" 2>&1 | tail -3
done
echo "--- auction_notice_scan $CITY"
/home/kevin/.hermes/tools/python-3.14.7+202****0901-linux-x64/bin/python3 "$S/auction_notice_scan.py" "$CITY" 2>&1 | tail -3
for step in auction_landuse_scan auction_area_scan auction_txn_scan auction_district_scan auction_market_scan; do
  echo "--- $step $CITY"
  python3 "$S/$step.py" "$CITY" 2>&1 | tail -3
done
echo "--- report_gen"
python3 "$S/auction_report_gen.py" "$CITY" 2>&1 | tail -8
echo "=== 第二任務($CITY) ALL DONE $(date +%F' '%T)"
