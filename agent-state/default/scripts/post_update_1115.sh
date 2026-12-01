#!/usr/bin/env bash
# post-update 收尾：等更新結束→重打補丁→開 webapp→重啟→驗證→回報 TG
set -u
export PATH=/usr/local/bin:/usr/bin:/bin:$HOME/.local/bin
LOG=~/.hermes/cache/scratch/post_update_1115.log
exec >>"$LOG" 2>&1
echo "=== post-update start $(date '+%F %T') ==="

# 1. 等 hermes update 結束（最多 30 分）
for i in $(seq 1 120); do
  pgrep -f 'hermes update' >/dev/null || break
  sleep 15
done
echo "update process gone: $(date '+%T')"
sleep 20

# 2. 重打 scratch-72h 補丁（若 autostash 沒自動還原）
cd /mnt/d/hermes-agent
if grep -q 'os.environ.get("SCRATCH_MAX_IDLE_HOURS"' hermes_constants.py; then
  echo "patch: autostash 已自動還原"
else
  git apply /home/kevin/hermes-backups/local-patch-scratch-72h.diff 2>&1
  grep -q 'os.environ.get("SCRATCH_MAX_IDLE_HOURS"' hermes_constants.py && echo "patch: 手動重打成功" || echo "patch: !! 套用失敗"
fi
grep -q SCRATCH_MAX_IDLE_HOURS ~/.hermes/.env && echo "env: SCRATCH_MAX_IDLE_HOURS 在 .env" || echo "env: !! .env 缺 SCRATCH_MAX_IDLE_HOURS"

# 3. 開 webapp
hermes config set webapp.enabled true && echo "webapp.enabled=true"

# 4. 讓補丁+設定生效：官方 in-band 優雅重啟（SIGUSR1 → drain-aware service restart）
GWPID=$(systemctl --user show hermes-gateway -p MainPID --value)
[ "${GWPID:-0}" -gt 0 ] && kill -USR1 "$GWPID" && echo "SIGUSR1 -> gateway $GWPID"
sleep 30
for i in $(seq 1 12); do systemctl --user is-active --quiet hermes-gateway && break; sleep 10; done
NEWPID=$(systemctl --user show hermes-gateway -p MainPID --value)
echo "gateway: $(systemctl --user is-active hermes-gateway) pid $GWPID->$NEWPID $(date '+%T')"

# 5. 驗證
VER=$(hermes --version 2>/dev/null | head -1)
LINE=$(systemctl --user is-active hermes-line-tunnel)
DASH=$(curl -s -o /dev/null -w "%{http_code}" --max-time 10 http://127.0.0.1:9119/ 2>/dev/null)
CRON_A=$(hermes cron list 2>/dev/null | grep -cE '\[active\]')
CRON_P=$(hermes cron list 2>/dev/null | grep -cE '\[paused\]')
echo "version: $VER"; echo "line: $LINE"; echo "dashboard9119: $DASH"; echo "cron: active=$CRON_A paused=$CRON_P"

# 6. webapp 狀態與連結
sleep 20
WEB=$(hermes webapp --status 2>&1 | head -20)
echo "webapp status:"; echo "$WEB"
LINK=$(echo "$WEB" | grep -oE 'http://127\.0\.0\.1:[0-9]+/#tmp=[A-Za-z0-9_-]+' | head -1)
[ -z "$LINK" ] && LINK=$(echo "$WEB" | grep -oE 'http://127\.0\.0\.1:[0-9]+[^ ]*' | head -1)
echo "LINK=$LINK"

# 7. 回報 TG
MSG="✅ Hermes 更新完成
$VER
補丁 scratch72h: $(grep -q 'os.environ.get(\"SCRATCH_MAX_IDLE_HOURS\"' /mnt/d/hermes-agent/hermes_constants.py && echo OK || echo FAIL)
gateway: $(systemctl --user is-active hermes-gateway) / LINE: $LINE / dashboard: $DASH
cron: active=$CRON_A paused=$CRON_P（維護中全暫停，說『恢復任務』我再開回）
webapp: ${LINK:-未起來，見 post_update_1115.log}"
for i in 1 2 3 4 5; do
  hermes send -t telegram:6492216968 "$MSG" >/dev/null 2>&1 && { echo "TG sent"; break; }
  sleep 30
done
echo "=== post-update done $(date '+%F %T') ==="
