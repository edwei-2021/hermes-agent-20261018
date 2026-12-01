#!/bin/bash
# 5A 1120 續跑3（實價v2 → 公設掛回 → 地圖 → PDF）
set -x
cd ~/Task5/scripts/t5a1120
D=~/Task5/data/t5a1120
python3 r_cases1120.py || echo CASES_PARTIAL
python3 r_pubattach.py
python3 r_map1120b.py || echo MAPB_FAIL
python3 ~/Task5/scripts/t5a/t5a3_map1120.py || echo MAP_SKIP
python3 pdf1120.py && echo REDO1120_ALL_DONE || echo PDF_FAIL
bash "$HOME/.hermes/scripts/runlog.sh" 5Aredo1120 end "5A 11-20重做續跑3結束"
