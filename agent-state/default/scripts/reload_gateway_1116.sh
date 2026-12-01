#!/usr/bin/env bash
# 在 gateway 進程樹之外對其優雅重啟（載入新 LINE 憑證）
sleep 3
GP=$(systemctl --user show hermes-gateway -p MainPID --value)
if [ -n "$GP" ] && [ "$GP" != "0" ]; then
  kill -USR1 "$GP" && echo "USR1 sent to $GP $(date '+%T')" >> /home/kevin/.hermes/logs/line_reload.log
else
  echo "gateway MainPID not found $(date '+%T')" >> /home/kevin/.hermes/logs/line_reload.log
fi
