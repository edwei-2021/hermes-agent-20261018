#!/bin/bash
# 1127A 收尾鏈：非591層重抓 → hub 橋接 → 報告 TXT+KML → 投遞 TG 房地產群
# 前置：核心四區 priority=9 pending=0（由 run_1127a_watch.sh 判定後呼叫）
set -u
S="$HOME/Task1127A/scripts"
PY="python3"   # 系統 python 有 requests；原 managed venv 已不在原位
TG="telegram:-1004465846558"
DATE=$(date +%F)
LOG=/mnt/d/h-data/housedb/1127a-final.log
exec >>"$LOG" 2>&1
echo "=== FINAL CHAIN START $(date '+%F %T') ==="
echo "1127A：開始產暫存版報告（591 冷卻中，核心四區尚有約 2,300 筆未掃；非591層重抓＋housedb 現庫）。" | \
  "$HOME/.local/bin/hermes" send -t "$TG"

# 0) 資料層備份（首次）
BAK="$HOME/Task1127A/data_bak_pre_hub_1208"
[ -d "$BAK" ] || cp -r "$HOME/Task1127A/data" "$BAK"

# 1) 非591來源重抓（best-effort，掛掉沿用舊檔）
cd "$S"
for f in fetch_sinyi.py fetch_sinyi_sale.py fetch_yungcing_sale.py fetch_ptt_sale.py \
         fetch_lvr_rent.py fetch_park_sinyi.py fetch_park_sinyi_rent.py \
         fetch_park_ohmi.py fetch_park_ptt_rent.py; do
  echo "--- $f $(date '+%T')"
  timeout 900 "$PY" "$f" || echo "!! $f failed (沿用舊檔)"
done

# 2) 591 層：housedb 橋接（不動 591 站）
echo "--- hub1127a $(date '+%T')"
python3 hub1127a.py || { echo "1127A_HUB_FAILED"; exit 1; }

# 3) 報告＋KML
echo "--- report $(date '+%T')"
python3 report1127a.py | tail -3 || { echo "1127A_REPORT_FAILED"; exit 1; }
echo "--- kml $(date '+%T')"
python3 kml1127a.py || echo "!! kml failed"

# 4) 投遞
TXT="$HOME/Task1127A/任務1127A-合江街1km-公寓2至4樓銷售與套房租金-$DATE.txt"
K1="$HOME/Task1127A/任務1127A-合江街1km-銷售公寓-$DATE.kml"
K2="$HOME/Task1127A/任務1127A-合江街1km-套房出租-$DATE.kml"
if [ -f "$TXT" ]; then
  sendf() {  # $1=路徑 $2=說明——hermes send -f 是「檔內容當訊息本體」非附件；附件必須用 MEDIA: 語法
    o=$("$HOME/.local/bin/hermes" send -t "$TG" --json "$2
MEDIA:$1" 2>&1)
    echo "$o" | grep -q '"message_id"' && echo "sent $1" || { echo "!! SEND_FAILED $1"; echo "$o"; }
  }
  sendf "$TXT" "任務1127A 暫存版報告（housedb 現庫；591 冷卻至明早 07:57，掃完補最終版）"
  [ -f "$K1" ] && sendf "$K1" "1127A 出售公寓聚焦地圖（Google Earth / MyMaps 可開）"
  [ -f "$K2" ] && sendf "$K2" "1127A 套房出租分佈地圖"
  echo "1127A_FINAL_SENT $(date '+%F %T')"
else
  echo "1127A_TXT_MISSING"
fi
echo "=== FINAL CHAIN END $(date '+%F %T') ==="
