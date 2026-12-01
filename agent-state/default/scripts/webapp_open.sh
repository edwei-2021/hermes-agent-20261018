#!/usr/bin/env bash
# Hermes Webapp 啟動器（防呆版）：重試取連結→叫起瀏覽器；任何失敗都留訊息與 log
export PATH=/home/kevin/.local/bin:/usr/local/bin:/usr/bin:/bin
LOGD=~/.hermes/logs; LOG=$LOGD/webapp_open.log
mkdir -p "$LOGD"
log(){ echo "$(date '+%F %T') $*" >>"$LOG"; }

mint(){
  hermes webapp --no-open --skip-build 2>>"$LOG" \
    | grep -oE 'http://127\.0\.0\.1:9120/[^[:space:]]*ticket=[^[:space:]]*' | head -1
}

LINK=""
for i in 1 2 3; do
  LINK=$(mint)
  [ -n "$LINK" ] && break
  log "mint retry $i"
  sleep 3
done
if [ -z "$LINK" ]; then
  log "skip-build 三次都失敗，改完整模式重試（必要時重建 bundle）"
  LINK=$(hermes webapp --no-open 2>>"$LOG" | grep -oE 'http://127\.0\.0\.1:9120/[^[:space:]]*ticket=[^[:space:]]*' | head -1)
fi
if [ -z "$LINK" ]; then
  echo "❌ 取連結失敗。最近錯誤："
  tail -3 "$LOG"
  exit 1
fi

if /mnt/c/Windows/System32/cmd.exe /c start "" "$LINK" >/dev/null 2>&1; then
  log "browser opened"
  exit 0
else
  log "cmd start FAILED"
  echo "⚠ 瀏覽器叫不起來。請手動複製下面連結貼到瀏覽器（60 秒內有效）："
  echo ""
  echo "$LINK"
  exit 2
fi
