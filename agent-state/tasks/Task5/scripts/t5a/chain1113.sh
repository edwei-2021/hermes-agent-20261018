#!/bin/bash
# 任務5A 11-13 重跑鏈（掃描完成後啟動）
set -x
cd ~/Task5/scripts/t5a
B=~/Task5/data/t5a
TS=$(date +%H%M)
for f in main.json verify.json excluded.json final.json auc_ch.json sel5.json; do
  [ -f $B/$f ] && cp $B/$f $B/${f%.json}.bak1112_$TS.json
done
python3 t5a_cand.py 2>&1 | tail -2
python3 t5a_diff1113.py
python3 t5a_gonecheck1113.py 2>&1 | tail -3
# 主軌詳情增量（三分片並行）
for s in 0 1 2; do python3 t5a_fetch.py $s 3 >> $B/fetch1113_$s.log 2>&1 & done; wait
python3 t5a_pick.py 2>&1 | tail -3
python3 t5a_audit2.py 2>&1 | tail -2
python3 t5a_layout.py 2>&1 | tail -2
python3 t5a_merge.py 2>&1 | tail -3
python3 t5a_rules2.py 2>&1 | tail -2
python3 t5a_postmerge1113.py
# 電梯軌
python3 t5a_cand5.py 2>&1 | tail -2
for s in 0 1 2; do python3 t5a_fetch5.py $s 3 >> $B/fetch5_1113_$s.log 2>&1 & done; wait
python3 t5a_pick5.py 2>&1 | tail -2
python3 t5a_sub5.py 2>&1 | tail -2
python3 t5a_small_audit5.py 2>&1 | tail -2
python3 t5a_sel5.py 2>&1 | tail -3
python3 t5a_deadfilter1113.py
# 實價/租賃案例（增量）
python3 t5a_cases.py 2>&1 | tail -3
python3 t5a_cases5.py 2>&1 | tail -3
# PDF
PY=$(ls -d /home/kevin/.hermes/tools/python-3.14.7*/bin/python3 | head -1)
$PY t5a_pdf1113.py
echo CHAIN1113_DONE
