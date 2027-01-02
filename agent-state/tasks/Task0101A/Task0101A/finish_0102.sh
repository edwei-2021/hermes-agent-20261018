#!/usr/bin/env bash
# 0102 收工鏈：雙腿詳情齊後自動跑（merge→parse→finalize_sinyi→merge→雙軌報告）
# 由 wd_0102_detail.sh 清零段＋齊件偵測呼叫；冪等，可重複跑。
set -u
T=~/Task0101A
cd "$T" || exit 1
exec 9>".flock_finish"; flock -n 9 || { echo "finish 已在進行"; exit 0; }
D=$(date +%Y%m%d)
# 01-02 加速分片合併：w*.jsonl 併入主檔（pk 去重、原檔改名 .merged 保留），冪等
python3 - <<'PYEOF'
import json
from pathlib import Path
T = Path.home()/"Task0101A"
main = T/"sinyi_details.jsonl"
seen, keep = set(), []
for l in main.open(encoding="utf-8"):
    try: pk = str(json.loads(l)["pk"])
    except Exception: continue
    if pk not in seen:
        seen.add(pk); keep.append(l if l.endswith("\n") else l + "\n")
for w in sorted(T.glob("sinyi_details.w*.jsonl")):
    if w.name.endswith(".merged"): continue
    for l in w.open(encoding="utf-8"):
        try: pk = str(json.loads(l)["pk"])
        except Exception: continue
        if pk not in seen:
            seen.add(pk); keep.append(l if l.endswith("\n") else l + "\n")
    w.rename(w.with_suffix(w.suffix + ".merged"))
main.write_text("".join(keep), encoding="utf-8")
print(f"merge：主檔 {len(keep)} 筆（pk 去重）")
PYEOF
# 齊件偵測（雙腿佇列全零才跑收工；未齊＝只合併即退，供分片跑完時觸發）
Q=$(python3 - <<'PYEOF'
import json, csv, math
from pathlib import Path
T = Path.home()/"Task0101A"
def pks(pat):
    s = set()
    for f in T.glob(pat):
        for l in f.open(encoding="utf-8"):
            try: s.add(str(json.loads(l)["pk"]))
            except Exception: pass
    return s
def haversine(lat1, lon1, lat2, lon2):
    p = math.pi / 180
    a = math.sin((lat2-lat1)*p/2)**2 + math.cos(lat1*p)*math.cos(lat2*p)*math.sin((lon2-lon1)*p/2)**2
    return 2*6371000*math.asin(math.sqrt(a))
sd = pks("sinyi_details*.jsonl")
q = 0
try:
    done = pks("details.jsonl")
    with (T/"fetch_urls.csv").open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if str(r["pk"]) not in done: q += 1
except FileNotFoundError: q = 1
sq = 0
CLAT, CLON = 22.998963, 120.217171
try:
    with (T/"sinyi_list.jsonl").open(encoding="utf-8") as fh:
        for l in fh:
            r = json.loads(l)
            hn = str(r.get("houseNo") or "")
            if not hn or hn in sd or not r.get("latitude"): continue
            if haversine(CLAT, CLON, float(r["latitude"]), float(r["longitude"])) <= 2000: sq += 1
except FileNotFoundError: sq = 1
print(q + sq)
PYEOF
) || Q=1
if [ "${Q:-1}" -ne 0 ]; then echo "佇列未齊（殘 $Q）：僅合併，收工鏈暫不跑"; exit 0; fi
echo "[$(date '+%m-%d %H:%M')] QUEUE-CLEAN 收工鏈啟動" >> "$T/fetch_sinyi_detail.log"
python3 parse_sinyi_details_0102.py  || { echo "FAIL parse";  exit 1; }
python3 finalize_0101a.py            || { echo "FAIL finalize_591"; exit 1; }   # 01-02 教訓：591腿漏重跑＝「詳情未抓」標籤用舊快照（Ed 16:14 逮）
python3 build_pending_0102.py        || { echo "FAIL build_pending"; exit 1; }   # 01-02 教訓：pending.json/gone.json 須由當下 buckets 重建
python3 finalize_sinyi_0101a.py      || { echo "FAIL finalize_sinyi"; exit 1; }
python3 merge_tracks_0102.py         || { echo "FAIL merge"; exit 1; }
R0101_ROWS=final_rows_all.json R0101_PENDING=pending_all.json R0101_REJECTED=rejected_all.json \
  python3 gen_report_0101a.py        || { echo "FAIL report"; exit 1; }
cp -f REPORT-0101A.md "REPORT-0101A_${D}_雙軌正式版.md"
cp -f 0101A_銷售主軸_雙軌_今日.csv "0101A_銷售主軸_雙軌_${D}.csv"
# 主交付＝1127A 格式 txt（Ed 兩度指正自創格式；樣板正典 2026-12-16 定稿版）
python3 report_1127a_0102.py          || { echo "FAIL report1127a"; exit 1; }
tail -1 REPORT-0101A.md
