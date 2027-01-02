#!/usr/bin/env bash
# drop_pull.sh — 本機下行：pull 591relay-drop → 新交件檔進 inbox 入庫 → 對帳回報
# 輸出慣例（cron 依此判斷）：NOOP＝無新東西；其余行＝要回報的內容；ALERT 開頭＝異常
set -uo pipefail
G="$HOME/Task1222A/scripts/git_drop.sh"
D="$HOME/Task1222A/drop-repo"
INBOX="$HOME/Task1222A/inbox"
RECEIVER="$HOME/Task1222A/scripts/receive_phone_drop.py"
PY="/home/kevin/Rebuild202612/hermes-egressd/.venv/bin/python"
NAME_RE='^(591sale|591rent)-[a-z0-9-]+-[0-9]{8}T[0-9]{6}Z\.jsonl\.gz$'

"$G" pull >/dev/null 2>&1 || { echo "ALERT drop pull 失敗（token/網路？）"; exit 0; }
cd "$D" || exit 0
# 手機 detail 批（1231A租＋0101A售）→ 靜默入庫（pk去重冪等；異常才吭聲）
for ing in "$HOME/Task1231A/ingest_phone_detail.py" "$HOME/Task0101A/ingest_sale_0101a.py"; do
  [ -f "$ing" ] || continue
  if ! "$PY" "$ing" >> "$HOME/Task1222A/inbox/ingest_detail.log" 2>&1; then
    echo "ALERT 手機detail入庫失敗: $ing（見 inbox/ingest_detail.log）"
  fi
done
out=()
shopt -s nullglob
# v28.1（12-31 補洞）：租盤軌交件 591rent- 一併接（原本只收 sale，
# 12-31 台南租全市 3,408 列滯留 drop/ 没人入庫的實案）。
for f in drop/591sale-*.jsonl.gz drop/591rent-*.jsonl.gz; do
  b="$(basename "$f")"
  [[ "$b" =~ $NAME_RE ]] || continue
  mv "$f" "$INBOX/$b"
  out+=("收件 $b")
done
if [ ${#out[@]} -gt 0 ]; then
  "$G" push "archive drop $(date -u +%Y%m%dT%H%M%SZ)" || echo "WARN drop 歸檔 push 失敗（檔已入 inbox，不影響入庫）"
  printf '%s\n' "${out[@]}"
  "$PY" "$RECEIVER" 2>&1 | sed 's/^/入庫: /'
else
  # 對帳：今天有没有檔案/超額（NOOP 不輸出＝cron 靜音）
  if [ -f status/status.json ]; then
    "$PY" - "$D/status/status.json" <<'PY' | grep -v '^NOOP$' || true
import json, sys, datetime
s = json.load(open(sys.argv[1]))
today = datetime.date.today().strftime("%Y%m%d")
p = s.get("pages_today", 0)
if s.get("date") != today:
    print("NOOP")  # 狀態非今日＝今天沒跑（可能有原因，由晨報掌握）
elif p > 250:
    # v27（Ed 12-30 定案）：無日額、每輪額度制——超 250 降為參考行，不再 ALERT 擋
    print(f"手機今日累計 {p} 頁（每輪額度制·參考，非警示）")
elif s.get("breaker_level", 0) > 0:
    print(f"ALERT 手機熔斷 L{s['breaker_level']}（level 到頂需人工重置）")
else:
    print("NOOP")
PY
  fi
fi
