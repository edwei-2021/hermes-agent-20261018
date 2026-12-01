#!/usr/bin/env bash
# h_backup_reminder.sh — 每週提醒 Ed 手動備份 D 碟（stdout 直送 TG Home）
SZ=$(du -sh /mnt/d/h-data 2>/dev/null | cut -f1)
LAST=$(ls -1t /mnt/d/h-data/h-state-snapshots/h-state-*.tar.gz 2>/dev/null | head -1 | xargs -r basename)
FREE=$(df -h /mnt/d | awk 'NR==2{print $4}')
echo "本週備份提醒：/mnt/d/h-data（目前 $SZ，D 碟剩 $FREE）含資料池＋對話狀態每日快照（最新 $LAST）。請複製到外接碟/雲端一份。"
