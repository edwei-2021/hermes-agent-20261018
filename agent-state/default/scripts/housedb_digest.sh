#!/bin/bash
# housedb 每日摘要（08:30 → TG 購買群）
set -u
cd "$HOME/HouseDB/proto/skills/real-estate/listing-db-pipeline/scripts" || exit 1
OUT=$(PYTHONPATH=. timeout 120 python3 -m housedb \
  --db /mnt/d/h-data/housedb/houses.db \
  --data-dir /mnt/d/h-data/housedb changes 2>/dev/null)
# 低信心重複統計（去重信心度 <0.90 → 建議人工複核）
LOW=$(python3 - <<'PY' 2>/dev/null
import sqlite3
try:
    c = sqlite3.connect("/mnt/d/h-data/housedb/houses.db", timeout=60)
    n = c.execute("SELECT COUNT(*) FROM listing WHERE dedup_review=1").fetchone()[0]
    d = c.execute("SELECT COUNT(*) FROM listing WHERE duplicated<>0").fetchone()[0]
    print(f"重複標記 {d} 筆，其中低信心待人工複核 {n} 筆"
          "（看清單：python3 -m housedb dups）" if n else f"重複標記 {d} 筆，信心度全部達標")
except Exception:
    pass
PY
)
[ -z "$OUT" ] && [ -z "$LOW" ] && exit 0
{ printf 'housedb 每日摘要 %s\n%s\n' "$(date +%m-%d)" "$OUT"
  [ -n "$LOW" ] && printf '%s\n' "$LOW"; } | head -60
