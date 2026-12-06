#!/bin/bash
# 1127A 主流水線：5來源抓取→報告→hermes send 摘要＋txt檔到 TG 群
PY=/home/kevin/.hermes/installs/5871dde52aa74c7f/environments/c2e8246c8d4643b8b143536df9421bfa/venv/bin/python3.14
GRP=telegram:-1004465846558
cd ~/Task1127A/scripts || exit 1
mkdir -p ~/Task1127A/data
~/.hermes/scripts/runlog.sh 1127A start "定期掃描" 2>/dev/null
for s in fetch_591_sale fetch_591_rent fetch_sinyi fetch_yungcing_sale fetch_ptt_sale fetch_lvr_rent fetch_park_591 fetch_park_sinyi fetch_park_591_rent fetch_park_sinyi_rent fetch_park_ohmi fetch_park_ptt_rent; do
  echo "=== $s $(date '+%m-%d %H:%M:%S')"
  timeout 5400 "$PY" "$s.py" 2>&1 | tail -n 2 || echo "$s FAILED(續用舊檔)"
done
echo "=== fill_rent_floor $(date '+%m-%d %H:%M:%S')"
timeout 3000 "$PY" fill_rent_floor.py 2>&1 | tail -n 1 || echo "fill_rent_floor FAILED(續用舊檔)"
echo "=== fill_sale_shape $(date '+%m-%d %H:%M:%S')"
timeout 1500 "$PY" fill_sale_shape.py 2>&1 | tail -n 1 || echo "fill_sale_shape FAILED(續用舊檔)"
echo "=== refresh_sinyi_price $(date '+%m-%d %H:%M:%S')"
timeout 900 "$PY" refresh_sinyi_price.py 2>&1 | tail -n 2 || echo "refresh_sinyi_price FAILED(續用舊價)"
echo "=== watch_1127a $(date '+%m-%d %H:%M:%S')"
timeout 2400 "$PY" watch_1127a.py 2>&1 | tail -n 2 || echo "watch_1127a FAILED(續用舊檔)"
OUT=$("$PY" report1127a.py 2>&1)
echo "$OUT"
FN=$(echo "$OUT" | grep '^MEDIA:' | cut -d: -f2-)
SUM=$(echo "$OUT" | grep -v '^MEDIA:' | grep -v '^REPORT')
if [ -n "$FN" ] && [ -f "$FN" ]; then
  hermes send -t "$GRP" "$(printf '任務1127A 定期掃描完成（合江街55巷31號1公里｜公寓≥15坪・2-4樓銷售＋≤10坪套房出租・僅套房依距離排序＋銷售中車位＋出租車位・坡平/平面但入口機械、已排除純機械車位）\n%s\n完整清單附檔\nMEDIA:%s' "$SUM" "$FN")" -q
fi
# KML 地圖兩檔（銷售／出租分開，每筆含每坪單價＋排行）
KMLOUT=$("$PY" kml1127a.py 2>&1)
echo "$KMLOUT"
echo "$KMLOUT" | grep '^MEDIA:' | cut -d: -f2- | while read -r K; do
  [ -f "$K" ] && hermes send -t "$GRP" "$(printf '任務1127A KML地圖（每筆含每坪單價＋每坪單價排行，1＝最低；綠/黃/紅＝前/中/後段，1-10名編號圖釘）\n%s' "MEDIA:$K")" -q
done
# 標的存檔（Ed 12-01：快照PDF＋欄位明細，防下架失憶）
echo "=== archive_1127a $(date '+%m-%d %H:%M:%S')"
AOUT=$(timeout 5400 "$PY" archive_1127a.py 2>&1); echo "$AOUT" | tail -n 10
ACOV=$(echo "$AOUT" | grep '^COVERAGE' | head -1)
[ -n "$ACOV" ] && hermes send -t "$GRP" "任務1127A 標的存檔（下架前資訊保存）：$ACOV
明細=data/arch_items.jsonl、總覽表=/mnt/d/h-data/1127a-archive/index.csv、PDF=同址pdf/" -q
~/.hermes/scripts/runlog.sh 1127A end "完成並交付" 2>/dev/null
rm -rf /home/kevin/Task1127A/data/lock
