#!/usr/bin/env bash
# H 對話/狀態每日快照 → /mnt/d（SQLite online backup + tar；成功靜默，失敗才輸出→cron 通知）
set -uo pipefail
DBS="$HOME/.hermes/state.db"
DEST=/mnt/d/h-data/h-state-snapshots
STAGE=$(mktemp -d)
fail() { echo "⚠️ H 快照失敗(line $1): $2"; exit 1; }
trap 'fail $LINENO "$BASH_COMMAND"' ERR

mountpoint -q /mnt/d || fail 0 "/mnt/d 未掛載，跳過快照"
mkdir -p "$DEST"

# SQLite 線上備份（gateway 可繼續跑）＋完整性驗證；含 D 碟 door.db
for p in $DBS ~/.hermes/profiles/*/state.db; do
  [ -f "$p" ] || continue
  name=$(echo "$p" | sed "s|$HOME/.hermes/||;s|/|_|g")
  python3 - "$p" "$STAGE/$name" <<'PY'
import sqlite3, sys
src, dst = sys.argv[1], sys.argv[2]
s = sqlite3.connect(f"file:{src}?mode=ro", uri=True, timeout=60)
d = sqlite3.connect(dst)
with d:
    s.backup(d)
s.close(); d.close()
chk = sqlite3.connect(dst).execute("PRAGMA integrity_check").fetchone()[0]
if chk != "ok":
    raise SystemExit(f"integrity_check={chk} for {src}")
PY
done

# 打包：sessions(主＋所有衛星)+memories+cron+data+staged DB；.part→驗證→mv
OUT="$DEST/h-state-$(date +%Y%m%d-%H%M).tar.gz"
TAR_RC=0
tar -czf "$OUT.part" \
  -C "$HOME/.hermes" \
  --ignore-failed-read --warning=no-file-changed \
  --exclude='*.db-wal' --exclude='*.db-shm' --exclude='cache' --exclude='logs' \
  state.db sessions memories cron jobs.json data profiles/invest profiles/reporter profiles/rewriter profiles/scanner profiles/watchdog \
  -C "$STAGE" . 2>/dev/null || TAR_RC=$?
if [ "$TAR_RC" -gt 1 ]; then fail 0 "tar 出口碼 $TAR_RC"; fi   # 1=讀取中變動，可容忍
gzip -t "$OUT.part" 2>/dev/null || fail 0 "壓縮檔驗證失敗"
mv "$OUT.part" "$OUT"

# GFS 輪替：日 7／週 4／月 6
ls -1t "$DEST"/h-state-*.tar.gz 2>/dev/null | tail -n +8 | xargs -r rm -f
if [ "$(date +%u)" = 1 ]; then
  cp -f "$OUT" "$DEST/weekly-$(date +%G%V).tar.gz"
  ls -1t "$DEST"/weekly-*.tar.gz 2>/dev/null | tail -n +5 | xargs -r rm -f
fi
if [ "$(date +%d)" = 01 ]; then
  cp -f "$OUT" "$DEST/monthly-$(date +%Y%m).tar.gz"
  ls -1t "$DEST"/monthly-*.tar.gz 2>/dev/null | tail -n +7 | xargs -r rm -f
fi

# 任務資料池增量鏡像（jsonl/db/sqlite/xlsx＝append 型歷史，來源下架後重抓救不回）
MIR=/mnt/d/h-data/task-data-mirror
mkdir -p "$MIR"
for t in ~/Task* ~/purchase ~/HousePurchase ~/Task1127A ~/TaskTaipei; do
  [ -d "$t" ] || continue
  rsync -a --include='*/' --include='*.jsonl' --include='*.db' --include='*.sqlite*' \
    --include='*.pkl' --include='*.xlsx' --exclude='*' "$t/" "$MIR/$(basename "$t")/" 2>/dev/null || true
done

rm -rf "$STAGE"
exit 0
