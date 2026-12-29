#!/bin/bash
# cron 入口（thin wrapper）：新軌每日蒐集 P7 第二批。正體在
# ~/Rebuild202612/hermes-realestate-core/scripts/cron_daily.sh（L0 領證控速）。
# Ed 12-28 准：本機出口被 591∕信義攔住（paused(403/429)）→ 重撥 FloatIP1 換 IP 一次並重跑一輪；
# 換 IP 後仍擋或冷卻期內 → 不硬打，照原樣報人工（配額契約見 redial_floatip1_once.sh）。
CORE="$HOME/Rebuild202612/hermes-realestate-core/scripts/cron_daily.sh"
out=$(bash "$CORE" 2>&1); rc=$?
printf '%s\n' "$out"
if [[ $rc -ne 0 ]] && printf '%s' "$out" | grep -qE 'paused\(403/429\)|http_403|http_429'; then
  echo "→ 偵測 403/429 全停，依 Ed 12-28 准重撥換 IP 一次…"
  if bash "$HOME/.hermes/scripts/redial_floatip1_once.sh" daily-collect-block; then
    bash "$CORE"; exit $?
  fi
fi
exit $rc
