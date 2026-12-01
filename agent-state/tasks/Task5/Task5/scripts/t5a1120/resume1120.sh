#!/bin/bash
# 5A 1120 續跑（自 SB_FAIL 之後）
set -x
cd ~/Task5/scripts/t5a1120
D=~/Task5/data/t5a1120
M="bash $HOME/.hermes/scripts/runlog.sh 5Aredo1120"
python3 t5a_band.py; python3 t5a_dup2.py
python3 t5a_pick5.py || { echo PICK5_FAIL; exit 1; }
python3 t5a_small_audit5.py || echo SA5_SKIP
python3 t5a_sel5.py || { echo SEL5_FAIL; exit 1; }
python3 t5a_dup3.py
python3 r_pubfac.py
# ---- 租金鏈
while pgrep -f r_status1120.py >/dev/null; do sleep 30; done
python3 r_rent_ids.py && { for s in 0 1 2; do python3 r_rent_fetch.py $s 3 >$D/log_rentfetch_$s.txt 2>&1 & done; wait; } \
  && { for s in 0 1 2; do python3 r_rent_kind.py $s 3 >$D/log_rentkind_$s.txt 2>&1 & done; wait; } \
  && python3 r_rent_match.py || echo RENT_PARTIAL
# ---- 信義章
python3 r_sinyi.py || echo SY_FAIL
# ---- 狀態補查與收尾
python3 r_status1120.py
python3 r_postmerge1120.py && python3 r_gonedetail1120.py || { echo SP_FAIL; exit 1; }
# ---- 都更五軌
python3 ur_1110a.py; python3 ur_sel5.py; python3 ev_check.py; python3 ev_check2.py; python3 ur_report.py
python3 - <<'PY'
import json, os
B = os.path.expanduser('~/Task5/data/t5a1120')
new = json.load(open(B + '/1110a1120_tiered.json', encoding='utf-8'))
try:
    old = json.load(open('/home/kevin/共同任務1110A/data/1110a_tiered.json', encoding='utf-8'))
    for k, v in old.items():
        new.setdefault(k, v)
    json.dump(new, open(B + '/1110a1120_tiered.json', 'w'), ensure_ascii=False)
    print('URMERGE n=', len(new))
except Exception as e:
    print('URMERGE', e)
PY
# ---- 實價＋地圖＋PDF
python3 r_cases1120.py || echo CASES_PARTIAL
python3 r_map1120b.py || echo MAPB_FAIL
python3 ~/Task5/scripts/t5a/t5a3_map1120.py || echo MAP_SKIP
python3 pdf1120.py && echo REDO1120_ALL_DONE || echo PDF_FAIL
$M end "5A 11-20重做續跑結束"
