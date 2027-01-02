#!/usr/bin/env bash
# 1231A 透天詳情佇列：00:06 額度重置後續抓（冪等，至多 3 pass，抓滿 63 收工）
cd "$HOME/Task1231A" || exit 1
target=$(date -d "tomorrow 00:06" +%s)
now=$(date +%s)
[ $((target - now)) -gt 43200 ] && target=$(date -d "today 00:06" +%s)
echo "queue sleep $((target - now))s -> 00:06 $(date -Iseconds)" >> tt_queue.log
sleep $((target - now))
for p in 1 2 3; do
  python3 fetch_tt_details.py >> tt_queue.log 2>&1
  n=$(wc -l < tt_details.jsonl 2>/dev/null || echo 0)
  echo "PASS$p rows=$n $(date -Iseconds)" >> tt_queue.log
  [ "${n:-0}" -ge 63 ] && break
  sleep 180
done
n=$(wc -l < tt_details.jsonl 2>/dev/null || echo 0)
echo "QUEUE DONE rows=$n $(date -Iseconds)" >> tt_queue.log
