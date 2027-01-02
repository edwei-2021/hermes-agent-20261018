#!/usr/bin/env python3
# 01-02 教訓（Ed 16:14 逮「詳情未抓」假標籤）：finalize_0101a.py 只寫 buckets.json，
# merge_tracks_0102.py 讀的 pending.json/gone.json 必須由本腳本從【當下】buckets 重建，
# 否則 merge 會吃到舊快照。時序：finalize_0101a → 本腳本 → merge_tracks。
import json
from pathlib import Path

T = Path.home() / "Task0101A"

def rank(x):
    return (1 if (x.get("raw_gz") or x.get("html")) else 0,
            x.get("ts_utc") or x.get("ts") or "")

# 詳情池（與 finalize 同口徑：有 raw 的完整記錄 > 手機簡配版）
DETS = {}
for fp in [T / "details.jsonl",
           Path.home() / "Task1231A/details_sale.jsonl",
           Path.home() / "Task1231A/tt_details.jsonl",
           Path.home() / "Task1231A/phone_detail.jsonl"]:
    if not fp.exists():
        continue
    for ln in fp.open(encoding="utf-8"):
        try:
            r = json.loads(ln)
        except Exception:
            continue
        pk = str(r.get("pk") or "")
        if pk and (pk not in DETS or rank(r) >= rank(DETS[pk])):
            DETS[pk] = r

b = json.load((T / "buckets.json").open(encoding="utf-8"))
out = []
for x in b.get("b座標待確認", []):
    y = dict(x)
    y["reason"] = y["why"] = "座標待確認（詳情pin與門牌帶/OSM待對）"
    y["pre_dist_m"] = y.get("est_dist_m") or y.get("pre_dist_m")
    out.append(y)
for x in b.get("c待補資料", []):
    y = dict(x)
    rec = DETS.get(str(x.get("pk"))) or {}
    y["reason"] = y["why"] = f"詳情抓取異常(http={rec.get('http')}、無raw)—待重抓"
    y["pre_dist_m"] = y.get("est_dist_m") or y.get("pre_dist_m")
    out.append(y)

json.dump(out, (T / "pending.json").open("w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
json.dump(b.get("gone下架", []), (T / "gone.json").open("w", encoding="utf-8"),
          ensure_ascii=False)
print(f"pending.json={len(out)}（b={len(b.get('b座標待確認', []))} "
      f"c={len(b.get('c待補資料', []))}） gone.json={len(b.get('gone下架', []))}")
