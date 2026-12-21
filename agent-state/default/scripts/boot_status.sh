#!/usr/bin/env bash
# boot_status.sh — Hermes 開機啟動看門狗
# 追蹤啟動里程碑，寫狀態檔；全綠→TG Home 時間軸一則；逾時未齊→發「卡在哪裡」警報，恢復後補發 ✓。
# 由 systemd user unit hermes-boot-status.service 於開機時觸發。
# 狀態檔: ~/.hermes/data/boot_status.txt    日誌: journalctl --user -u hermes-boot-status
set -u
DATA=~/.hermes/data
STATUS=$DATA/boot_status.txt
MARK=$DATA/.boot_status_announced
GLOG=~/.hermes/logs/gateway.log
TG="telegram:6492216968"
STRATA_PORT="${BOOT_STRATA_PORT:-8081}"
DRY="${BOOT_STATUS_DRY:-0}"

mkdir -p "$DATA"
BOOT_ID=$(cat /proc/sys/kernel/random/boot_id)
T0=$(date +%s)
BOOT_T=$(uptime -s 2>/dev/null | cut -d' ' -f2-)
BOOT_DAY=$(date -d "$BOOT_T" '+%m-%d %a' 2>/dev/null)
BOOTED_MIN=$(( (T0 - $(date -d "$BOOT_T" +%s)) / 60 ))

# systemd 開機環境 PATH 不含 ~/.local/bin，裸 hermes 會 command not found（11-10 教訓）→ 解析絕對路徑
HERMES_BIN=""
for c in "$HOME/.local/bin/hermes" "$HOME/.hermes/bin/hermes" "$(command -v hermes 2>/dev/null)"; do
  [ -n "$c" ] && [ -x "$c" ] && HERMES_BIN="$c" && break
done

log() { echo "[$(date '+%m-%d %H:%M:%S')] $*" >> "$DATA/boot_status.log"; echo "[$(date '+%H:%M:%S')] $*" >> "$STATUS"; logger -t boot-status "$*" 2>/dev/null; }
send() {
  log "SEND: $(echo "$1" | tr '\n' '|')"
  [ "$DRY" = "1" ] && { echo "--- DRY RUN MESSAGE ---"; echo "$1"; return 0; }
  if [ -z "$HERMES_BIN" ]; then log "SEND FAILED: hermes launcher not found (looked in ~/.local/bin, ~/.hermes/bin, PATH)"; return 1; fi
  "$HERMES_BIN" send -t "$TG" "$1" >>"$STATUS" 2>&1 || log "SEND FAILED (exit $?): 檢查 gateway/telegram 連線"
}

# 開機超過 30 分才啟動（例如手動補跑）→ 只更新狀態檔，不發訊息
SILENT=0
[ "$BOOTED_MIN" -gt 30 ] && [ "${BOOT_STATUS_IGNORE_AGE:-0}" != "1" ] && SILENT=1 && log "late start (booted ${BOOTED_MIN}min ago) → silent mode"

# --- 里程碑探測 ---
m_gateway() { systemctl --user is-active --quiet hermes-gateway.service; }
m_telegram() { tail -n 80 "$GLOG" 2>/dev/null | grep -q "Telegram polling confirmed healthy"; }
m_line() { systemctl --user is-active --quiet hermes-line-tunnel.service; }
m_strata() {
  H=$(ip route 2>/dev/null | awk '/default/ {print $3; exit}')
  C=$(curl -s -m 5 -o /dev/null -w "%{http_code}" "http://${H:-127.0.0.1}:${STRATA_PORT}/v1/models" 2>/dev/null)
  [ "$C" = "401" ] || [ "$C" = "200" ]
}

# 里程碑抵達時間（一旦抵達就記下）
R_GATEWAY="✗"; R_TG="✗"; R_LINE="✗"; R_STRATA="✗"
now_hm() { date '+%H:%M'; }

DEADLINE_ALERT=$((T0 + 180))   # 3 分未齊 → 卡住警報
DEADLINE_ESC=$((T0 + 600))     # 10 分仍未齊 → 升級警報
DEADLINE_QUIT=$((T0 + 900))    # 15 分收工
ALERTED=0; ESCALATED=0; ANNOUNCED=0
grep -q "$BOOT_ID" "$MARK" 2>/dev/null && ANNOUNCED=1

timeline() {
  printf '%s\n' "🌙 Hermes 開機時間軸（$BOOT_DAY，開機 $BOOT_T）" \
    "✓ 開機 $BOOT_T" \
    "$([ "$R_GATEWAY" != "✗" ] && echo "✓" || echo "✗") gateway $R_GATEWAY" \
    "$([ "$R_TG" != "✗" ] && echo "✓" || echo "✗") Telegram $R_TG" \
    "$([ "$R_LINE" != "✗" ] && echo "✓" || echo "✗") LINE 隧道 $R_LINE" \
    "$([ "$R_STRATA" != "✗" ] && echo "✓" || echo "✗") Strata 推論 $R_STRATA"
}

while :; do
  [ "$R_GATEWAY" = "✗" ] && m_gateway && R_GATEWAY=$(now_hm) && log "milestone gateway@$R_GATEWAY"
  [ "$R_TG" = "✗" ] && m_telegram && R_TG=$(now_hm) && log "milestone telegram@$R_TG"
  [ "$R_LINE" = "✗" ] && m_line && R_LINE=$(now_hm) && log "milestone line@$R_LINE"
  [ "$R_STRATA" = "✗" ] && m_strata && R_STRATA=$(now_hm) && log "milestone strata@$R_STRATA"

  READY=0
  [ "$R_GATEWAY" != "✗" ] && [ "$R_TG" != "✗" ] && [ "$R_STRATA" != "✗" ] && READY=1

  # 狀態檔首行永遠是當下結論（tail -1 即知卡在哪）
  { echo "# boot $BOOT_ID since $BOOT_T"; timeline
    if [ "$READY" = 1 ]; then echo "== READY (關鍵3項齊: gateway+telegram+strata; LINE 為輔助)";
    else echo "== NOT READY 卡住處: $([ "$R_GATEWAY" = "✗" ] && echo -n 'gateway '); $([ "$R_TG" = "✗" ] && echo -n 'telegram '); $([ "$R_STRATA" = "✗" ] && echo -n 'strata')"; fi
  } > "$STATUS"

  if [ "$READY" = 1 ] && [ "$ALERTED" = 1 ]; then
    [ "$SILENT" = 0 ] && send "✅ Hermes 已自行恢復
$(timeline)"
    ALERTED=0
  fi

  if [ "$READY" = 1 ] && [ "$ANNOUNCED" = 0 ] && [ "$SILENT" = 0 ]; then
    send "🌙 Hermes 啟動完成（歷時 $(( ($(date +%s) - T0) / 60 ))分）
$(timeline)"
    echo "$BOOT_ID" > "$MARK" 2>/dev/null; ANNOUNCED=1; READY_FINAL=1
    [ "$DRY" = "1" ] && rm -f "$MARK"
    [ "$READY_FINAL" = 1 ] && log "watchdog quit (ready)" && break
  fi
  # 開機早期已公告過（例如重複觸發）或 silent 模式，且一切就緒 → 更新狀態檔後即退出
  [ "$READY" = 1 ] && [ "$ALERTED" = 0 ] && { [ "$ANNOUNCED" = 1 ] || [ "$SILENT" = 1 ]; } && log "watchdog quit (ready, no announce needed)" && break

  if [ "$READY" = 0 ] && [ "$ALERTED" = 0 ] && [ "$(date +%s)" -ge "$DEADLINE_ALERT" ]; then
    [ "$SILENT" = 0 ] && send "⚠️ Hermes 啟動未完成（已 $(( ($(date +%s) - T0) / 60 )) 分）
$(timeline)
查: journalctl --user -u hermes-gateway -n 50"
    ALERTED=1
  fi
  if [ "$READY" = 0 ] && [ "$ALERTED" = 1 ] && [ "$ESCALATED" = 0 ] && [ "$(date +%s)" -ge "$DEADLINE_ESC" ]; then
    [ "$SILENT" = 0 ] && send "🔴 Hermes 啟動逾時 10 分仍未就緒
$(timeline)"
    ESCALATED=1
  fi
  [ "$(date +%s)" -ge "$DEADLINE_QUIT" ] && { log "watchdog quit (15min)"; break; }
  sleep 5
done

# 記憶新鮮度看門狗（Ed 12-20）：一週以上沒動過的記憶條目，開機時問 Ed；
# 無可問事項＝靜默。同步執行（oneshot service 退出會連同 cgroup 內背景程序
# 一併回收，背景化反而可能被中途殺掉）；本體吞異常，不影響開機判定結果。
/usr/bin/python3 "$HOME/.hermes/scripts/mem_fresh_watch.py" || true

# 原始產物七天看門狗 U3（Ed 12-20 裁決：raw 無限保留、七天沒用到開機問
# 一次；問過七天內沉默）。同上同步執行＋吞異常。
/usr/bin/python3 "$HOME/.hermes/scripts/raw_evict_watch.py" || true
