#!/bin/bash
# v7 chain: wait fetch5 -> pick5 -> sub5 -> audit5(3 shards) -> sel5 -> cases5 -> ur5
cd ~/Task5 || exit 1
while pgrep -f t5a_fetch5.py >/dev/null 2>&1; do sleep 20; done
echo "== pick5 =="; python3 scripts/t5a/t5a_pick5.py
echo "== sub5 =="; python3 scripts/t5a/t5a_sub5.py
echo "== audit5 =="
A4SHARD=0 A4NSHARD=3 python3 scripts/t5a/t5a_small_audit5.py >/dev/null 2>&1 &
A4SHARD=1 A4NSHARD=3 python3 scripts/t5a/t5a_small_audit5.py >/dev/null 2>&1 &
A4SHARD=2 A4NSHARD=3 python3 scripts/t5a/t5a_small_audit5.py >/dev/null 2>&1 &
wait
echo "== sel5 =="; python3 scripts/t5a/t5a_sel5.py
echo "== cases5 =="; python3 scripts/t5a/t5a_cases5.py 2>&1 | tail -2
echo "== ur5 =="; python3 ~/共同任務1110A/scripts/ur_sel5.py 2>&1 | tail -3
echo CHAIN5_DONE
