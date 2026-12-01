#!/usr/bin/env bash
export PATH="$HOME/.local/bin:$PATH"
echo "【每週 D 碟備份提醒】"
if ! mountpoint -q /mnt/d; then echo "⚠️ /mnt/d 未掛載，以下數字不適用"; else
  echo "D 碟 h-data 體積: $(du -sh /mnt/d/h-data 2>/dev/null | cut -f1)（磁碟剩餘 $(df -h /mnt/d | tail -1 | awk '{print $4}')）"
  echo "最近對話快照: $(ls -t /mnt/d/h-data/h-state-snapshots/h-state-*.tar.gz 2>/dev/null | head -1 | xargs -r basename)"
  AGE_H=$(( ( $(date +%s) - $(stat -c %Y "$(ls -t /mnt/d/h-data/h-state-snapshots/h-state-*.tar.gz 2>/dev/null | head -1)" 2>/dev/null || echo 0) ) / 3600 ))
  [ "$AGE_H" -gt 26 ] && echo "⚠️ 快照已 ${AGE_H} 小時未更新，請查 h-state-snapshot-daily"
  echo
  echo "請手動備份 /mnt/d/h-data（門牌庫/實價池/快照）到異地或外接碟"
fi
PRS=$(gh pr list --repo edwei-2021/hermes-agent-20261018 --state open --json number,title,url --jq '.[] | "PR#\(.number) \(.title) \(.url)"' 2>/dev/null)
[ -n "$PRS" ] && { echo "待合併 PR（合併＝建立 main 回滾點）:"; echo "$PRS"; }
