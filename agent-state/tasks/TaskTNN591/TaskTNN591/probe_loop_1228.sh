#!/bin/bash
# 591+信義 IP 復活探測迴圈：每 20 分鐘各探一站，三同生產軌。雙 OK 即收工，最多 10 小時。
cd ~/TaskTNN591
export HERMES_EGRESSD_REPO=~/Rebuild202612/hermes-egressd
PY=~/Rebuild202612/hermes-egressd/.venv/bin/python
for i in $(seq 1 30); do
  r591=$(timeout 120 "$PY" -u probe2_sale_1228.py 2>/dev/null | tail -1); [ $? -eq 124 ] && r591="PROBE-HANG(timeout)"
  rsin=$(timeout 120 "$PY" -u probe_sinyi_1228.py 2>/dev/null | tail -1); [ $? -eq 124 ] && rsin="SINYI-HANG(timeout)"
  [ -z "$r591" ] && r591="PROBE-HANG(killed)"
  [ -z "$rsin" ] && rsin="SINYI-HANG(killed)"
  ts=$(date '+%m-%d %H:%M')
  echo "[$ts] 591: $r591 | 信義: $rsin"
  if echo "$r591" | grep -q "PROBE-OK" && echo "$rsin" | grep -q "SINYI-OK"; then
    echo "BOTH-OK 出口復活，可重啟量產"; exit 0
  fi
  sleep 1200
done
echo "PROBE-LOOP-END 10h 內未復活"
