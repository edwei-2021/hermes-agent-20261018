#!/usr/bin/env bash
# 0101A 補資料進度回報：信義腿＋本機詳情，每10分鐘一行 PROGRESS，信義腿終態報 SINYI-DONE
AUD=$HOME/.hermes/logs/egressd_audit.jsonl
DET=$HOME/Task0101A/details.jsonl
START=$(date +%s)
BASE_AUD=$(grep -c '"bsinyi' "$AUD" 2>/dev/null || echo 0)
BASE_DET=$(wc -l < "$DET" 2>/dev/null || echo 0)
for i in $(seq 1 36); do
  sleep 600
  RUN=$(pgrep -f "cron_daily.sh --tasks tnnsinyi" | head -1)
  NA=$(grep -c '"bsinyi' "$AUD" 2>/dev/null || echo 0)
  ND=$(wc -l < "$DET" 2>/dev/null || echo 0)
  MIN=$(( ($(date +%s) - START) / 60 ))
  if [ -z "$RUN" ]; then
    POOL=$(python3 -c "import sqlite3,datetime
con=sqlite3.connect('/mnt/d/h-data/datacore/pools/tnnsinyi_sinyi.db',timeout=30);con.execute('PRAGMA busy_timeout=30000')
n,mx=con.execute('SELECT COUNT(*),MAX(updated_at) FROM records').fetchone()
print(str(n)+' 筆，最後更新 '+datetime.datetime.fromtimestamp(mx or 0).strftime('%m-%d %H:%M'))" 2>/dev/null || echo "池暫不可讀")
    echo "SINYI-DONE 信義腿已結束：池 $POOL；本輪信義外連 +$((NA-BASE_AUD)) 筆；本機詳情 +$((ND-BASE_DET)) 件；已跑 ${MIN} 分"
    exit 0
  fi
  echo "PROGRESS 信義外連 +$((NA-BASE_AUD)) 筆｜本機詳情 +$((ND-BASE_DET)) 件｜已跑 ${MIN} 分"
done
echo "PROGRESS 上報窗口結束（360分），信義腿若仍在跑由完成通知收尾"
