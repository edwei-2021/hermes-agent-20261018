#!/bin/bash
# 5B chain: wait scan -> cand -> fetch(4) -> sel -> audit -> elev -> final -> cases -> ur
cd ~/Task5B || exit 1
exec 9>data/t5b/.chain5b.lock
flock -n 9 || { echo "chain5b already running"; exit 0; }
while pgrep -f t5b_scan.py >/dev/null 2>&1; do sleep 20; done
echo "== cand =="; python3 scripts/t5b/t5b_cand.py
echo "== fetch x4 =="
for i in 0 1 2 3; do python3 scripts/t5b/t5b_fetch.py $i 4 >> data/t5b/fetch_$i.log 2>&1 & done
wait
echo "== sel =="; python3 scripts/t5b/t5b_sel.py
echo "== audit =="; python3 scripts/t5b/t5b_audit.py 2>&1 | tail -3
echo "== elev =="; python3 scripts/t5b/t5b_elev.py 2>&1 | tail -2
echo "== final =="; python3 scripts/t5b/t5b_final.py
echo "== cases =="; python3 scripts/t5b/t5b_cases.py 2>&1 | tail -2
echo "== ur =="; python3 ~/共同任務1110A/scripts/ur_5b.py 2>&1 | tail -3
echo CHAIN5B_DONE
