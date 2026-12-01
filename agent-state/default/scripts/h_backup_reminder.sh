#!/usr/bin/env bash
# h_backup_reminder.sh — 每週提醒 Ed 手動備份 D 碟＋列開著的状态 PR（stdout 直送 TG Home）
export PATH="$HOME/.local/bin:$PATH"
SZ=$(du -sh /mnt/d/h-data 2>/dev/null | cut -f1)
LAST=$(ls -1t /mnt/d/h-data/h-state-snapshots/h-state-*.tar.gz 2>/dev/null | head -1 | xargs -r basename)
FREE=$(df -h /mnt/d | awk 'NR==2{print $4}')
PRS=$(gh pr list --repo edwei-2021/hermes-agent-20261018 --state open --json number,title,url --jq '.[] | "PR#\(.number) \(.title) \(.url)"' 2>/dev/null || true)
MSG="本週備份提醒：/mnt/d/h-data（目前 $SZ，D 碟剩 $FREE）含資料池＋對話狀態每日快照（最新 $LAST）。請複製到外接碟/雲端一份。"
if [ -n "$PRS" ]; then
  MSG="$MSG"$'\n\n'"待合併的狀態備份 PR（合併＝把主幹推到最新，每個合併點可回滾）："$'\n'"$PRS"
fi
echo "$MSG"
