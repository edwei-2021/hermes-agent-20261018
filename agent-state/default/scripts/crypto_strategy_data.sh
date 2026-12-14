#!/usr/bin/env bash
# 每週資料刷新（cron crypto-strategy-data 週日06:00）：重抓271日1m＋重算A2先驗。
# 正典輸出靜音（stdout 空=不推播），過程記 log。
S="$HOME/CryptoResearch/strategy"
LOG="$S/data_refresh.log"
{
  date
  /usr/bin/python3 "$S/fetch_1m.py" 2>&1 | tail -2
  "$S/../ft-venv/bin/python" "$S/engine/refresh_baseline.py" 2>&1 | tail -4
  /usr/bin/python3 "$S/engine/macro_daily.py" 2>&1 | tail -2
} >> "$LOG" 2>&1
exit 0
