#!/usr/bin/env bash
# h_state_snapshot.sh — 對話歷史 live DB 不可搬 D 碟（9p 鎖會腐db），改每日快照到 D 供 Ed 備份
set -euo pipefail
DEST=/mnt/d/h-data/h-state-snapshots
STAGE=$(mktemp -d /tmp/hsnap.XXXXXX)
trap 'rm -rf "$STAGE"' EXIT
mkdir -p "$DEST"

# SQLite 安全備份（線上備份，不用停 gateway）
for db in ~/.hermes/state.db ~/.hermes/profiles/*/state.db; do
  [ -f "$db" ] || continue
  rel=$(realpath --relative-to="$HOME/.hermes" "$db")
  mkdir -p "$STAGE/$(dirname "$rel")"
  python3 - "$db" "$STAGE/$rel" <<'EOF'
import sqlite3, sys
src = sqlite3.connect(sys.argv[1])
dst = sqlite3.connect(sys.argv[2])
src.backup(dst)
src.close(); dst.close()
EOF
done

# 隨附：sessions、記憶、排程、資料池符鍵指向清單
tar czf "$DEST/h-state-$(date +%Y%m%d-%H%M).tar.gz" \
  -C "$HOME/.hermes" --ignore-failed-read \
  sessions profiles/invest/sessions memories cron/jobs.json data \
  -C "$STAGE" . 2>/dev/null

# 只留最近 7 份
ls -1t "$DEST"/h-state-*.tar.gz | tail -n +8 | while read -r f; do rm -f "$f"; done

# 體積異常告警（正常約 30-60MB gzip）
SIZE=$(stat -c%s "$DEST"/h-state-*.tar.gz | sort -n | tail -1)
if [ "${SIZE:-0}" -lt 1000000 ]; then
  echo "H 快照異常：最新檔只有 $((SIZE/1024))KB，請檢查 h_state_snapshot.sh"
fi
