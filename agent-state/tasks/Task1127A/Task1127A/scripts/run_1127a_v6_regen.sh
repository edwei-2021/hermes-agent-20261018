#!/bin/bash
# 1127A v2 重產：車位 kind 誤染修正後（hub→report→kml，跳過非591 fetcher 與 591 站）
set -u
S="$HOME/Task1127A/scripts"
TG="telegram:-1004465846558"
DATE=$(date +%F)
LOG=/mnt/d/h-data/housedb/1127a-final.log
exec >>"$LOG" 2>&1
echo "=== V6 REGEN START $(date '+%F %T') ==="
cd "$S" || exit 1
python3 hub1127a.py || { echo "1127A_HUB_FAILED"; exit 1; }
cp "$HOME/Task1127A/data_bak_pre_hub_1208/state.json" "$HOME/Task1127A/data/state.json"
python3 report1127a.py || echo "!! report failed"
python3 kml1127a.py || echo "!! kml failed"
TXT="$HOME/Task1127A/任務1127A-合江街1km-公寓2至4樓銷售與套房租金-$DATE.txt"
K1="$HOME/Task1127A/任務1127A-合江街1km-銷售公寓-$DATE.kml"
K2="$HOME/Task1127A/任務1127A-合江街1km-套房出租-$DATE.kml"
sendf() {
  o=$("$HOME/.local/bin/hermes" send -t "$TG" --json "$2
MEDIA:$1" 2>&1)
  echo "$o" | grep -q '"message_id"' && echo "sent $1" || { echo "!! SEND_FAILED $1"; echo "$o"; }
}
if [ -f "$TXT" ]; then
  sendf "$TXT" "任務1127A 暫存版 v6（修正：591租賃假價全清—規格表租金正典；第五節實價改門牌庫實測定位46件；車位四閘生效；明早補最終版）"
  [ -f "$K1" ] && sendf "$K1" "1127A v6 地圖①：銷售公寓聚焦（含自車位節歸回的含車位住宅）"
  [ -f "$K2" ] && sendf "$K2" "1127A v6 地圖②：套房出租分佈"
  echo "1127A_V6_SENT $(date '+%F %T')"
else
  echo "1127A_TXT_MISSING"
fi
echo "=== V6 REGEN END $(date '+%F %T') ==="
