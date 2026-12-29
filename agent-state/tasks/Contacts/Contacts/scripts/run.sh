#!/usr/bin/env bash
# 啟動名片 web 服務（預設 port 8765）：自動停掉舊服務再起新的
# 用法: scripts/run.sh [port]
cd "$(dirname "$0")/.." || exit 1
PORT="${1:-8765}"
PID=$(ss -ltnp 2>/dev/null | grep ":$PORT" | grep -oP 'pid=\K[0-9]+' | head -1)
if [ -n "$PID" ]; then
  echo "停止 port $PORT 舊服務 (pid $PID)"
  kill "$PID"; sleep 1
fi
echo "啟動 http://127.0.0.1:$PORT"
exec python3 scripts/contacts_web.py "$PORT"
