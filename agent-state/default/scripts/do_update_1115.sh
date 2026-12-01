#!/usr/bin/env bash
# 用 systemd-run 跑的更新主體（獨立於 gateway session，不會被回合收掉）
set -u
export PATH=/home/kevin/.local/bin:/usr/local/bin:/usr/bin:/bin
LOG=~/.hermes/cache/scratch/update_1115b.log
exec >>"$LOG" 2>&1
echo "=== update start $(date '+%F %T') ==="
cd /mnt/d/hermes-agent || exit 1
hermes update --branch main --switch-branch --backup --yes
echo "=== update exit $? $(date '+%F %T') ==="
