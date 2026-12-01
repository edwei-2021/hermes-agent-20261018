#!/bin/bash
# 任務5A 11-20 重做主線（正典舊格式管線）
set -x
cd ~/Task5/scripts/t5a1120
D=~/Task5/data/t5a1120
O=~/Task5/data/t5a
M="bash ~/.hermes/scripts/runlog.sh 5Aredo1120"
mkdir -p $D
# ---- seed 快取（增量池，只準附掛不準重寫）
[ -f $D/.seeded ] || {
  cp -n $O/det_*.jsonl $D/ 2>/dev/null
  cp -n $O/elev.jsonl $O/geoc.jsonl $O/audit2.jsonl $O/layout.jsonl $D/ 2>/dev/null
  cp -n $O/cases.json $O/pubfac_dom.jsonl $O/pubfac_raw.jsonl $D/ 2>/dev/null
  cp -n $O/smallaudit.jsonl $O/smallaudit2.jsonl $O/smallaudit5.jsonl $D/ 2>/dev/null
  cp -n $O/rent_kind.jsonl $O/serp_verdict.json $D/ 2>/dev/null
  cp -n $O/台北市_1120.jsonl $O/台北市_1113.jsonl $D/ 2>/dev/null
  touch $D/.seeded
}
$M start "5A 11-20主線重做啟動（舊格式管線）"
python3 r0_prev.py || { echo S0_FAIL; exit 1; }
# ---- 平行支線：狀態覆核（前版∪新章；已在跑則跳過）
pgrep -f r_status1120.py >/dev/null || nohup python3 r_status1120.py >$D/log_status.txt 2>&1 &
# ---- 1 候選
python3 r1_cand.py && python3 t5a_cand5.py || { echo S1_FAIL; exit 1; }
# ---- 2 預篩
python3 r2_pre.py || { echo S2_FAIL; exit 1; }
# ---- 3 詳情
for s in 0 1 2; do
  nohup python3 r3_fetch.py $s 3 >$D/log_fetch_$s.txt 2>&1 &
done
wait
# ---- 4 pick 主鏈
python3 t5a_pick.py && python3 t5a_geoc.py && python3 t5a_pick.py && python3 t5a_elev.py && python3 t5a_pick.py || { echo S4_FAIL; exit 1; }
# ---- 5 稽核
python3 t5a_audit2.py; python3 t5a_layout.py
# ---- 6 組裝
python3 t5a_merge.py || { echo S6_FAIL; exit 1; }
# ---- B 電梯章
python3 t5a_pick5.py && python3 t5a_small_audit5.py && python3 t5a_sel5.py || { echo SB_FAIL; exit 1; }
python3 t5a_band.py; python3 t5a_dup2.py; python3 t5a_dup3.py; python3 r_pubfac.py
# ---- 租金鏈（支線等 status）
wait
python3 r_rent_ids.py && { for s in 0 1 2; do nohup python3 r_rent_fetch.py $s 3 >$D/log_rentfetch_$s.txt 2>&1 & done; wait; } \
  && { for s in 0 1 2; do nohup python3 r_rent_kind.py $s 3 >$D/log_rentkind_$s.txt 2>&1 & done; wait; } \
  && python3 r_rent_match.py || echo RENT_PARTIAL
# ---- 信義章
python3 r_sinyi.py || echo SY_FAIL
# ---- 收尾：狀態補查（新章件；先等背景那支跑完）
while pgrep -f r_status1120.py >/dev/null; do sleep 30; done
python3 r_status1120.py
python3 r_postmerge1120.py && python3 r_gonedetail1120.py || { echo SP_FAIL; exit 1; }
# ---- 都更五軌（增量）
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
except Exception as e:
    print('URMERGE', e)
print('URMERGE n=', len(new))
PY
# ---- 實價＋地圖＋PDF
python3 r_cases1120.py
python3 r_map1120b.py
python3 ~/Task5/scripts/t5a/t5a3_map1120.py || echo MAP_SKIP
python3 pdf1120.py && echo REDO1120_ALL_DONE || echo PDF_FAIL
$M end "5A 11-20主線重做完成鏈結束"
