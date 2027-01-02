#!/usr/bin/env python3
"""手機交件收件器：inbox/*.jsonl.gz → 驗證 → datacore 入庫 → 報告。

用法：
  receive_phone_drop.py            # 掃 inbox/
  receive_phone_drop.py FILE ...   # 指定檔（Hermes 附件路徑直接丟進來）

入庫池：t03_591phone（raw 全量池，與本機 t03_591 同形制；池不加 geo/比率預篩
＝Ed 11-07 池紀律）。1127A 半徑口徑在報告層套，不在池層。
執行 python：egressd venv（同 cron_daily）。
"""
from __future__ import annotations

import gzip
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

_ROOT = Path.home() / "Rebuild202612" / "hermes-realestate-core"
for _p in (_ROOT, _ROOT.parent / "hermes-datacore", _ROOT.parent / "hermes-egressd"):
    if _p.is_dir() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from datacore import Datacore  # noqa: E402

TASK, SRC = "t03", "591phone"
POOL = f"{TASK}_{SRC}"
DB = "/mnt/d/h-data/datacore"
import os  # noqa: E402
DB = os.environ.get("PHONE_RELAY_DB", DB)  # 測試用覆寫
BASE = Path.home() / "Task1222A"
INBOX, PROC, REPS = BASE / "inbox", BASE / "processed", BASE / "reports"
# TG 落檔常帶 doc_<hash>_ 前綴（機器人收件常見），剝掉後再比正規檔名，否則整批被擋。
# v28（Ed 12-31 令）：租盤軌交件 591rent-…（欄位契約 core rows_rent_591）。
NAME_RE = re.compile(r"^(?:doc_[0-9a-f]{6,}+_)?591(sale|rent)-([a-z0-9-]+)-(\d{8}T\d{6}Z)\.jsonl\.gz$")


def load_batch(path: Path) -> tuple[dict, list[dict]]:
    with gzip.open(path, "rt", encoding="utf-8") as g:
        raw = g.read()
    # 逐行切分只用 "\n"（splitlines 會在 U+0085/U+2028 斷行，12-25 教訓）；
    # 手機舊版 deliver 曾把 title 內 U+0085 換成真換行 → 斷列，這裡癒合重組。
    lines = [l for l in raw.split("\n") if l.strip()]
    if not lines:
        raise ValueError("空檔")
    meta = json.loads(lines[0])
    if meta.get("kind") != "batch-meta":
        raise ValueError("首行非 batch-meta")
    if meta.get("schema") not in ("t03-591-row-v1", "t03-591-row-v2"):
        raise ValueError(f"schema 不符：{meta.get('schema')}")
    rows, buf, heals = [], "", 0
    for l in lines[1:]:
        cand = l if not buf else buf + "\n" + l
        try:
            rows.append(json.loads(cand, strict=False))
            buf = ""
        except json.JSONDecodeError:
            buf = cand
            heals += 1
    if buf:
        raise ValueError(f"末尾有無法解析的殘列：{buf[:60]}…")
    if heals:
        print(f"WARN 癒合斷列 {heals} 處（title 含分隔字元，已重組）")
    # 斷列癒合後，meta 宣告數＝真實列數＋斷列片段數，比對要扣掉癒合數
    if len(rows) != meta.get("rows") - heals:
        raise ValueError(f"列數不符：宣告 {meta.get('rows')}−癒合 {heals} 實收 {len(rows)}")
    return meta, rows


def ingest(path: Path) -> dict:
    m = NAME_RE.match(path.name)
    if not m:
        raise ValueError(f"檔名不合規格：{path.name}")
    tx = m.group(1)   # v28：sale／rent 交件軌別（檔名即正證，與行內 tx_kind 交叉核對）
    meta, rows = load_batch(path)
    fetched = int(datetime.strptime(meta["ts_utc"], "%Y%m%dT%H%M%SZ")
                  .replace(tzinfo=timezone.utc).timestamp())
    records, bad = [], 0
    for r in rows:
        pk = str(r.get("pk") or "")
        if not pk or r.get("tx_kind") != tx:
            bad += 1
            continue
        # 591 售／租 houseid 為兩套 ID 空間，同池共表——租盤鍵加命名空間，絕不碰撞售盤
        key = pk if tx == "sale" else f"rent:{pk}"
        records.append({"key": key, "payload": r,
                        "source_url": r.get("url") or "",
                        "fetched_at": fetched})
    dc = Datacore(DB)
    try:
        dc.pool_register(POOL, source_url=f"phone://{meta['device']}",
                         freshness_max_days=30, gone_rounds=3)
    except Exception:  # 已在冊
        pass
    # datacore 冪等鍵：v28 起納入 source（租／售軌別）——租售同秒交件屬正常事，
    # 舊鍵（裝置＋秒）會把後到批次誤判重放吞帳（v28 單元測抓出）。
    round_id = (f"phone-{meta['device']}-{meta.get('source', 'na')}-"
                f"{meta['ts_utc']}")
    res = dc.ingest(POOL, records, trace_id=round_id, scan_round_id=round_id)
    summary = {"file": path.name, "device": meta["device"],
               "ts_utc": meta["ts_utc"], "declared_rows": meta.get("rows"),
               "pages": meta.get("pages"), "ingested": len(records),
               "bad_rows": bad, "ingest_result": res,
               "received_at": int(time.time())}
    REPS.mkdir(parents=True, exist_ok=True)
    (REPS / f"{path.name}.report.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=1))
    PROC.mkdir(parents=True, exist_ok=True)
    path.rename(PROC / path.name)
    return summary


def main(argv: list[str]) -> int:
    files = [Path(a) for a in argv[1:]] or sorted(INBOX.glob("*.jsonl.gz"))
    if not files:
        print("inbox 無待收檔")
        return 0
    ok, fail = 0, 0
    for f in files:
        try:
            s = ingest(f)
            print(f"OK {s['file']}：入庫 {s['ingested']} 列"
                  f"（宣告 {s['declared_rows']}／不良 {s['bad_rows']}，"
                  f"{s['pages']} 頁，device {s['device']}）")
            ok += 1
        except Exception as e:  # noqa: BLE001
            print(f"FAIL {f.name}：{type(e).__name__}: {e}")
            fail += 1
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
