#!/bin/bash
# 3A＋5A 重做（雙源版）主編排 2026-11-20
# 順序：591兩市池 → 等信義高雄sale → select3a → rent_pool3a → match3a → report3a_v3
# 5A 591台北全量池接在同一 BFF 佇列之後（避免並行觸發節流）
set -x
cd ~/Task3
S3=~/Task3/data/tsmc5/scan3A

echo STAGE1_591_SCAN_START
python3 scripts/house_scan_1107.py 台南市 高雄市
cp ~/Task3/data/scan_1107/台南市.jsonl ~/Task3/data/scan_1107/高雄市.jsonl "$S3/"
echo STAGE1_591_SCAN_DONE

echo STAGE2_WAIT_SINYI_KS
while ! grep -q 'SINYI_SCAN_DONE 高雄市 sale' ~/Task3/data/sinyi/run_cron.log 2>/dev/null; do sleep 60; done
# 591 池雙向新鮮度（新扫 vs 舊 scan3A 備份）
cp "$S3/台南市.jsonl" "$S3/台南市.jsonl.bak1102" 2>/dev/null
echo STAGE2_OK

cd scripts/tsmc5
echo STAGE3_SELECT3A
python3 select3a.py || { echo 3A_REDO_FAIL_select; exit 1; }
echo STAGE4_RENTPOOL
python3 rent_pool3a.py || echo 3A_REDO_WARN_rentpool
echo STAGE5_MATCH3A
python3 match3a.py || { echo 3A_REDO_FAIL_match; exit 1; }
echo STAGE6_REPORT
python3 report3a_v3.py || { echo 3A_REDO_FAIL_report; exit 1; }
echo 3A_REDO_DONE

echo STAGE7_5A_591_TAIPEI
python3 ~/Task5/scripts/t5a/t5a_scan1120.py && echo 5A_POOL_591_DONE || echo 5A_POOL_591_FAIL
echo ORCHESTRATOR_ALL_DONE
