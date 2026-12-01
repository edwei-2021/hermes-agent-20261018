#!/bin/bash
# 1127A cron 觸發器（no_agent script）：detached 啟動主流水線，本腳本立即結束
# 報告完成時由 pipeline1127a.sh 自行 hermes send 到群
LK=/home/kevin/Task1127A/data/lock
if ! mkdir "$LK" 2>/dev/null; then
  if [ -f "$LK/pid" ] && kill -0 "$(cat $LK/pid)" 2>/dev/null; then
    exit 0   # 上一輪還在跑，靜默略過
  fi
  rm -rf "$LK"; mkdir "$LK"
fi
setsid bash /home/kevin/Task1127A/scripts/pipeline1127a.sh >> /home/kevin/Task1127A/data/log_run.txt 2>&1 &
echo $! > "$LK/pid"
exit 0
