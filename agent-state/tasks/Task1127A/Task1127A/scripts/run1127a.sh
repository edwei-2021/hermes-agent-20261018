#!/bin/bash
# 1127A 定期執行：5來源抓取→報告→stdout摘要（cron no_agent 用；摘要含MEDIA路徑）
PY=/home/kevin/.hermes/installs/5871dde52aa74c7f/environments/c2e8246c8d4643b8b143536df9421bfa/venv/bin/python3.14
cd ~/Task1127A/scripts || exit 1
mkdir -p ~/Task1127A/data
~/.hermes/scripts/runlog.sh 1127A start "定期掃描" 2>/dev/null
for s in fetch_591_sale fetch_591_rent fetch_sinyi fetch_yungcing_sale fetch_ptt_sale fetch_lvr_rent; do
  echo "=== $s $(date '+%H:%M:%S')"
  $PY "$s.py" 2>&1 | tail -n 3 || { echo "$s retry"; $PY "$s.py" 2>&1 | tail -n 3; }
done
$PY report1127a.py 2>&1
~/.hermes/scripts/runlog.sh 1127A end "完成" 2>/dev/null
