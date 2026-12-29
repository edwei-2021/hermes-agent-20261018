#!/usr/bin/env bash
# FloatIP1 開機重撥（Ed 12-28 令：每次重新開機重新撥號一次）。
# 由 systemd user unit hermes-redial-floatip1.service 於開機觸發。
# boot_id 冪等：同一開機期重複 start 不重撥；下次開機 boot_id 變 → 自然再撥。
# Windows 端 rasdial.exe 開機後就緒時點不可控 → 重試迴圈（20 次 × 30s ≈ 10 分）。
# 最終失敗 → TG Home DM 告警（系統類只進 Home，禁進群）。日誌 ~/.hermes/data/redial_floatip1_boot.log
set -u
DATA=$HOME/.hermes/data; LOG=$DATA/redial_floatip1_boot.log
HERMES_BIN="${HERMES_BIN:-$HOME/.local/bin/hermes}"
TG="telegram:6492216968"
BOOT_ID=$(cat /proc/sys/kernel/random/boot_id)
MARK=$DATA/.floatip1_redial_bootid
mkdir -p "$DATA"
ts() { date '+%m-%d %H:%M:%S'; }

if [[ -f "$MARK" && "$(cat "$MARK" 2>/dev/null)" == "$BOOT_ID" ]]; then
  echo "本開機期已重撥過（boot_id 相符），跳過"; exit 0
fi

for i in $(seq 1 20); do
  if out=$(bash "$HOME/.hermes/scripts/redial_floatip1.sh" 2>&1); then
    echo "[$(ts)] boot 重撥成功 (attempt $i): $(echo "$out" | tail -1)" >> "$LOG"
    echo "$BOOT_ID" > "$MARK"
    echo "$out"; exit 0
  fi
  echo "[$(ts)] boot 重撥 attempt $i 失敗: $(echo "$out" | tail -1)" >> "$LOG"
  sleep 30
done

msg="⚠ FloatIP1 開機重撥失敗（20 次／10 分用盡），出口未上撥號線。請人工確認 Windows 撥號 FloatIP1 與憑證檔。日誌：$LOG"
echo "[$(ts)] $msg" >> "$LOG"
printf '%s' "$msg" | HERMES_HOME=$HOME/.hermes "$HERMES_BIN" send -t "$TG" >/dev/null 2>&1 || true
echo "$msg" >&2
exit 1
