#!/bin/bash
# guard_tg_home.sh — sysops 投递防回滾守衛（Ed 12-09）
# 偵測 run_*.sh/tgwrap.sh 的「路由行」被改回 DM 6492216968 → 自動改回 TG Home 群
# 1004465846558，並記 log（時間戳＋被改檔）供揪回寫兇手對時鐘。註解中的說明性
# DM 數字不算命中：只看 telegram: 前綴的路由引用。
d="$(cd "$(dirname "$0")" && pwd)"
LOG=/home/kevin/.hermes/data/tg_home_guard.log
fixed=""
for f in "$d"/run_*.sh "$d"/tgwrap.sh; do
  [ -f "$f" ] || continue
  if grep -q "telegram:6492216968" "$f"; then
    sed -i 's/telegram:6492216968/telegram:-1004465846558/g' "$f"
    fixed="$fixed $(basename "$f")"
  fi
done
if [ -n "$fixed" ]; then
  echo "$(date '+%F %T') ROLLED-BACK-DETECTED rewrote:$fixed" >> "$LOG"
fi
# 1206B prompt 同檢（jobs.json 由 hermes 管，只報不改，改由守衛外 cron 處置）
if grep -q "telegram:6492216968" /home/kevin/.hermes/profiles/sysops/cron/jobs.json; then
  echo "$(date '+%F %T') JOBS-JSON-DM-REF detected" >> "$LOG"
fi
exit 0
