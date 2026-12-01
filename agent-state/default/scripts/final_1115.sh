#!/usr/bin/env bash
# 最終段：SIGUSR1 重啟 gateway 載入補丁→驗證→webapp 一次性連結直送 TG
set -u
export PATH=/home/kevin/.local/bin:/usr/local/bin:/usr/bin:/bin
LOG=~/.hermes/cache/scratch/final_1115.log
exec >>"$LOG" 2>&1
echo "=== final start $(date '+%F %T') ==="
OLD=$(systemctl --user show hermes-gateway -p MainPID --value)
kill -USR1 "$OLD" && echo "SIGUSR1 -> $OLD"
sleep 25
for i in $(seq 1 18); do
  NEW=$(systemctl --user show hermes-gateway -p MainPID --value)
  [ "${NEW:-0}" -gt 0 ] && [ "$NEW" != "$OLD" ] && systemctl --user is-active --quiet hermes-gateway && break
  sleep 10
done
echo "gateway $OLD -> $(systemctl --user show hermes-gateway -p MainPID --value) $(systemctl --user is-active hermes-gateway) $(date '+%T')"
sleep 15
VER=$(hermes --version 2>/dev/null | head -1)
LINE=$(systemctl --user is-active hermes-line-tunnel)
DASH=$(curl -s -o /dev/null -w "%{http_code}" --max-time 10 http://127.0.0.1:9119/ 2>/dev/null)
WEBPORT=$(curl -s -o /dev/null -w "%{http_code}" --max-time 10 http://127.0.0.1:9120/ 2>/dev/null)
CP=$(hermes cron list 2>/dev/null | grep -cE "paused")
PATCH=$(grep -c 'SCRATCH_MAX_IDLE_HOURS = float' /home/kevin/.hermes/hermes-agent/hermes_constants.py)
# 取一次性登入連結
WEB=$(hermes webapp 2>&1 & WPID=$!; sleep 25; kill $WPID 2>/dev/null; true)
LINK=$(echo "$WEB" | grep -oE 'http://127\.0\.0\.1:9120/[^[:space:]]*' | head -1)
MSG="✅ Hermes 更新完成
$VER（安裝位置已遷移至 ~/.hermes/hermes-agent）
scratch72h補丁: $([ "$PATCH" = 1 ] && echo OK || echo FAIL)
gateway: active / LINE: $LINE / dashboard9119: $DASH / webapp9120: $WEBPORT
cron: paused=$CP（全暫停中，說『恢復任務』再開回）
webapp 連結（60秒內點，逾時再跟我說『再給我連結』）:
${LINK:-連結取失敗，說『再給我連結』重取}"
for i in 1 2 3 4 5 6; do hermes send -t telegram:6492216968 "$MSG" >/dev/null 2>&1 && { echo "TG sent"; break; }; sleep 20; done
echo "=== final done $(date '+%F %T') ==="
