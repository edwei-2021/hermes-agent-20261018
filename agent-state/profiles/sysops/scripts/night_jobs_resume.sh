#!/bin/bash
# 恢復 12-26 凌晨暫停的夜盤job（pause 原因：讓 Ed 關機不被紅燈擋，見 shutdown-go-check）
# 经 tgwrap.sh 執行：stdout→TG Home DM
set -u
H=~/.local/bin/hermes
ok=1
for spec in "invest 1ce4061a4a25" "sysops eb9cc6383162"; do
  set -- $spec
  $H cron resume -p "$1" "$2" 2>/dev/null || $H cron resume "$2" 2>/dev/null || ok=0
done
if [ "$ok" = 1 ]; then out="夜盤job已自動恢復：us-track-latenight＋strata-usage-attribution（12-26凌晨暫停收尾）"
else out="⚠夜盤job自動恢復失敗，請手動：hermes cron resume -p invest 1ce4061a4a25 / -p sysops eb9cc6383162"; fi
echo "$out"
HERMES_HOME=/home/kevin/.hermes ~/.local/bin/hermes send -t telegram:6492216968 "$out" 2>/dev/null || true
