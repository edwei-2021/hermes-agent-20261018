#!/usr/bin/env bash
# P1（Ed 12-10 批准）：housedb 系爬蟲起跑前讓路掃描循環。
# 動機：housedb 與 scanloop 是兩套獨立請求預算，但共用同一 IP 打 591/信義；
# 12-10 回填 429 事件中雙併發是加成來源。本腳本等 scanloop running 清空才放行。
# 用法: scanloop_wait_idle.sh [最长等待秒, 默认1200]；exit 0=可開跑, 1=逾時應跳過本轮。
# 另偵測「已在跑的 housedb crawl 本體」防 daily crawl 與 backfill 互撞。
STATE="$HOME/.hermes/data/scanloop/state.json"
MAX="${1:-1200}"
for ((t=0; t<MAX; t+=60)); do
  n=$(python3 -c "import json;print(len(json.load(open('$STATE')).get('running') or {}))" 2>/dev/null); n=${n:-0}
  # 注意：pgrep -c 找不到時會輸出 0 並以 exit 1 收場，不可再接 || echo 0（會疊成 "0\n0"）
  # 只認爬蟲實體（python3 -m housedb ...）；不能用 housedb.*crawl——外層腳本檔名
  # housedb_daily_crawl.sh 會自匹配，讓路腳本永遠等到逾時（12-10 實測踩中）。
  # 只認爬蟲本體（python3 -m housedb … crawl），不能用 [h]ousedb.*crawl：
  # 呼叫端 housedb_daily_crawl.sh 的 cmdline 會被正則匹配→讓路腳本永遠等到逾時（12-12 教訓）。
  m=$(pgrep -fc -- "[-]m housedb.*crawl" 2>/dev/null); m=${m:-0}
  if [ "${n:-0}" -eq 0 ] && [ "${m:-0}" -eq 0 ]; then
    exit 0
  fi
  sleep 60
done
exit 1
