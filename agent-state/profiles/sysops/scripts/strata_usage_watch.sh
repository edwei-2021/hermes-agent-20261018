#!/usr/bin/env bash
# Strata/GPU 用量歸因記錄器 (Ed 要求 2026-10-30)
# 每5分鐘由 cron 執行(script-only,不經LLM)。所有取樣寫入 strata-usage.log;
# 只有「GPU忙但Hermes無任何會話活動」= 來源不明時才輸出告警(經cron送Telegram)。
LOG="$HOME/.hermes/data/strata-usage.log"
TS=$(date '+%F %T')

# --- Hermes 自身卡住自檢(Ed 12-19):有發現才產生文字,同因4小時去重在 py 內 ---
STUCK=$(python3 "$HOME/.hermes/profiles/sysops/scripts/hermes_stuck_check.py" 2>/dev/null)
STUCK_SENT=no

GPU=$(nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader,nounits 2>/dev/null)
UTIL=$(echo "$GPU" | cut -d, -f1 | tr -d ' ')
MEM=$(echo "$GPU" | cut -d, -f2 | tr -d ' ')
[ -z "$UTIL" ] && { echo "$TS ERROR nvidia-smi failed" >> "$LOG"; exit 0; }

# --- 歸因資訊(只在忙時收集,省開銷) ---
if [ "$UTIL" -ge 20 ]; then
  SESS=$(python3 -c "
import json
try:
    d=json.load(open('$HOME/.hermes/runtime/active_sessions.json'))
    es=d.get('entries',[])
    print(';'.join(f\"{e.get('surface','?')}:{e.get('session_id','?')[-8:]}\" for e in es) or 'none')
except Exception as e: print('readerr')
" 2>/dev/null)
  NSESS=$(python3 -c "
import json
try: print(len(json.load(open('$HOME/.hermes/runtime/active_sessions.json')).get('entries',[])))
except Exception: print(0)
" 2>/dev/null)
  GW=$(journalctl --user -u hermes-gateway --since "-5 min" --no-pager 2>/dev/null | grep -ciE 'compacting|tool_executor|chat_completion|provider wait|auxiliary')
  SCRATCH=$(find "$HOME/.hermes/cache/scratch" -maxdepth 1 -newermt "-5 minutes" -printf "%f " 2>/dev/null | head -c 160)
  echo "$TS BUSY util=${UTIL}% vram=${MEM}MiB sessions=[$SESS] gw_llm_lines=${GW} scratch5m=[${SCRATCH}]" >> "$LOG"
  # 來源不明:GPU忙、無活躍會話、gateway也無LLM活動 → 負載來自Hermes之外(Windows側)
  # 同因去重(Ed 12-12):2小時內同因只報一次,壓抑期間靜默但照常記 log。
  if [ "${NSESS:-0}" -eq 0 ] && [ "${GW:-0}" -eq 0 ]; then
    NOW=$(date +%s)
    LAST=$(cat "$HOME/.hermes/data/strata-usage.lastalert" 2>/dev/null || echo 0)
    if [ $((NOW - LAST)) -ge 7200 ]; then
      if [ "${LAST:-0}" -eq 0 ]; then NOTE="（本小時內首次；同因 2 小時去重已啟動）"
      else NOTE="
（距上次告警已 $(( (NOW - LAST) / 60 )) 分鐘，期間同因 $(( (NOW - LAST) / 300 - 1 )) 次已去重 silence）"; fi
      echo "⚠️ Strata/GPU 來源不明告警 $TS
GPU ${UTIL}% / VRAM ${MEM}MiB,但 Hermes 活躍會話=0、gateway 近5分鐘無LLM活動。
→ 負載來自 Hermes 之外:請查 Windows 側 strata.exe / strata-vision.exe / LM Studio 的工作管理員 GPU 欄。
歸因日誌: $LOG${NOTE}${STUCK:+

$STUCK}"
      echo "$NOW" > "$HOME/.hermes/data/strata-usage.lastalert"
      [ -n "$STUCK" ] && STUCK_SENT=yes
    fi
  fi
else
  echo "$TS idle util=${UTIL}% vram=${MEM}MiB" >> "$LOG"
fi

# GPU 沒事但自身卡住 → 單獨回報(只經 cron 出口進 TG Home)
if [ -n "$STUCK" ] && [ "$STUCK_SENT" = no ]; then
  echo "$STUCK"
fi

# 保留約10天(每5分鐘一行)
tail -n 3000 "$LOG" > "$LOG.tmp" 2>/dev/null && mv "$LOG.tmp" "$LOG"
exit 0
