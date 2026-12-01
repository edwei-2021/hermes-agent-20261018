#!/usr/bin/env bash
# 更新後收尾 b：等 hermes update 程序結束→重打補丁→開 webapp→SIGUSR1 優雅重啟→驗證→回報 TG
set -u
export PATH=/home/kevin/.local/bin:/usr/local/bin:/usr/bin:/bin
LOG=~/.hermes/cache/scratch/post_update_1115b.log
exec >>"$LOG" 2>&1
echo "=== post-update start $(date '+%F %T') ==="

# 1. 等更新主體 unit 結束（最多 40 分；不用 pgrep——gateway 命令行內含 'hermes update' 字樣會誤匹配）
for i in $(seq 1 160); do
  [ "$(systemctl --user is-active hermes-do-update-1115.service 2>/dev/null)" = "active" ] || break
  sleep 15
done
sleep 20
echo "update gone: $(date '+%T')"

# 2. 檢查補丁（更新 autostash 可能已自動還原）
cd /mnt/d/hermes-agent
if grep -q 'os.environ.get("SCRATCH_MAX_IDLE_HOURS"' hermes_constants.py; then
  echo "patch: 在"
else
  git stash list | grep -q autostash && git stash pop 2>&1 | tail -2
  grep -q 'os.environ.get("SCRATCH_MAX_IDLE_HOURS"' hermes_constants.py || \
    git apply /home/kevin/hermes-backups/local-patch-scratch-72h.diff 2>&1
  grep -q 'os.environ.get("SCRATCH_MAX_IDLE_HOURS"' hermes_constants.py && echo "patch: 重打成功" || echo "patch: !! 失敗"
fi

# 3. 開 webapp
hermes config set webapp.enabled true && echo "webapp=on"

# 4. 官方 in-band 優雅重啟（drain-aware）
GWPID=$(systemctl --user show hermes-gateway -p MainPID --value)
[ "${GWPID:-0}" -gt 0 ] && kill -USR1 "$GWPID" && echo "SIGUSR1 -> $GWPID"
sleep 30
for i in $(seq 1 12); do systemctl --user is-active --quiet hermes-gateway && break; sleep 10; done
echo "gateway: $(systemctl --user is-active hermes-gateway) $(date '+%T')"

# 5. 全鏈路驗證
VER=$(hermes --version 2>/dev/null | head -1)
LINE=$(systemctl --user is-active hermes-line-tunnel)
DASH=$(curl -s -o /dev/null -w "%{http_code}" --max-time 10 http://127.0.0.1:9119/ 2>/dev/null)
CA=$(hermes cron list 2>/dev/null | grep -cE '\[active\]'); CP=$(hermes cron list 2>/dev/null | grep -cE '\[paused\]')
echo "version: $VER"; echo "line: $LINE dash9119: $DASH cron: a=$CA p=$CP"
sleep 25
WEB=$(hermes webapp --status 2>&1)
LINK=$(echo "$WEB" | grep -oE 'http://127\.0\.0\.1:[0-9]+/[^[:space:]]*tmp=[A-Za-z0-9_-]+[^[:space:]]*' | head -1)
echo "webapp: $(echo "$WEB" | head -4)"

# 6. 回報 TG
MSG="✅ Hermes 更新完成
$VER
scratch72h補丁: $(grep -q 'SCRATCH_MAX_IDLE_HOURS = float' /mnt/d/hermes-agent/hermes_constants.py && echo OK || echo FAIL)
gateway: $(systemctl --user is-active hermes-gateway) / LINE: $LINE / dashboard: $DASH
cron: active=$CA paused=$CP（仍全暫停，說『恢復任務』再開回）
webapp連結: ${LINK:-未起來，見 post_update_1115b.log}"
for i in 1 2 3 4 5; do hermes send -t telegram:6492216968 "$MSG" >/dev/null 2>&1 && { echo "TG sent"; break; }; sleep 30; done
bash ~/.hermes/scripts/runlog.sh "系統維護-Hermes更新" end "完成 $VER"
echo "=== done $(date '+%F %T') ==="
