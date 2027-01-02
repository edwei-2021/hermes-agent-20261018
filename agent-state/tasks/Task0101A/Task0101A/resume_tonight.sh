#!/usr/bin/env bash
# 00:05 等 egressd 日額重置後續抓 0101A 本機售詳情；01:50 前必收（WSL 02:00 關機窗）
cd "$HOME/Task0101A" || exit 1
python3 - <<'EOF'
import time, datetime as dt
now = dt.datetime.now()
t = now.replace(hour=0, minute=5, second=0, microsecond=0)
if t <= now:
    t += dt.timedelta(days=1)
print(f"[wait] 睡到 {t}", flush=True)
time.sleep((t - now).total_seconds())
EOF
echo "[run] $(date '+%m-%d %H:%M') 開跑"
timeout 6200 python3 fetch_details_0101a.py --limit 350 >> fetch_day2.log 2>&1
rc=$?
echo "[end] $(date '+%m-%d %H:%M') rc=$rc"
tail -2 fetch_day2.log
wc -l details.jsonl
