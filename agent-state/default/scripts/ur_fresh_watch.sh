#!/usr/bin/env bash
# ur_fresh_watch.sh — 都更/實登資料池每月新鮮度檢查（cron no_agent：stdout 有內容才發送）
set -u
BASE=~/.hermes/data
PAGE='https://uro.gov.taipei/cp.aspx?n=3C7DB2F1081E962B&s=10BABB411EC728C6'
URLS=$(curl -sk --max-time 90 "$PAGE" | grep -oE 'https://www-ws\.gov\.taipei/[^"]+\.pdf' | sort -u | sha256sum | cut -d' ' -f1)
OLD=$(cat "$BASE/ur_watch_hash.txt" 2>/dev/null || echo none)
OUT=""
if [ -n "$URLS" ] && [ "$URLS" != "$OLD" ]; then
  OUT="uro.gov.taipei 更新地區頁附件清單變更（新公告/計畫書/計畫圖發布？）。請查該頁並更新 UA115 池（依 ~/.hermes/data/pool_registry.json）。"
  echo "$URLS" > "$BASE/ur_watch_hash.txt"
fi
LVR=$(ls /mnt/d/h-data/lvr-cache/season/ 2>/dev/null | grep -oE '1[0-9]{2}S[1-4]' | sort -u | tail -1)
LVR_OLD=$(cat "$BASE/lvr_watch_season.txt" 2>/dev/null || echo none)
if [ -n "$LVR" ] && [ "$LVR" != "$LVR_OLD" ]; then
  OUT="${OUT:+$OUT
}lvr-cache 最新季: $LVR_OLD -> $LVR（請確認新季實登/租賃已入池再用於報告）"
  echo "$LVR" > "$BASE/lvr_watch_season.txt"
fi
[ -n "$OUT" ] && printf '%s\n' "$OUT"
exit 0
