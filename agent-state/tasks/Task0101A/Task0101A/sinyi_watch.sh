#!/usr/bin/env bash
# 信義黑網覆核迴圈：每 20 分鐘探 www.sinyi.com.tw（TLS 能完成＝有 HTTP 回應即綠），
# 綠燈→跑正典信義台南腿一次（cron_daily.sh --tasks tnnsinyi）後收工；01:50 前無綠即收。
CD="$HOME/Rebuild202612/hermes-realestate-core/scripts/cron_daily.sh"
for i in $(seq 1 24); do
  sleep 1200
  hm=$(date +%H%M); [ "$hm" -ge 150 ] && { echo "[sinyi-watch] 01:50 收工，今日無綠"; exit 0; }
  code=$(timeout 25 curl -sS -o /dev/null -w "%{http_code}" --max-time 20 \
    -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36" \
    -H "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8" \
    -H "Accept-Language: zh-TW,zh;q=0.9" https://www.sinyi.com.tw/ 2>/dev/null)
  echo "[sinyi-watch] $(date '+%H:%M') code=$code"
  if [ "$code" != "000" ] && [ -n "$code" ]; then
    echo "[sinyi-watch] 綠燈：起跑信義台南腿（tnnsinyi）"
    bash "$CD" --tasks tnnsinyi 2>&1 | tail -5
    exit 0
  fi
done
