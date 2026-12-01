#!/usr/bin/env bash
# t5a 雙北租盤一輪：IDs → fetch(2分片) → kind(2分片)。舊池存檔不刪。
set -u
cd ~/Task5/data/t5a
[ -f rent_live_pool.jsonl ] && cp -f rent_live_pool.jsonl "rent_live_pool_$(date +%F -r rent_live_pool.jsonl).prev.jsonl"
python3 ~/Task5/scripts/t5a/rent_ids.py || exit 1
for s in 0 1; do python3 ~/Task5/scripts/t5a/rent_fetch.py $s 2 & done; wait
for s in 0 1; do python3 ~/Task5/scripts/t5a/rent_kind.py $s 2 & done; wait
echo "T5A_ROUND lines=$(wc -l < rent_live_pool.jsonl)"
