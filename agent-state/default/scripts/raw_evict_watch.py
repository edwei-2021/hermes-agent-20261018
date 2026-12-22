#!/usr/bin/env python3
"""U3 raw 產物七天看門狗（Ed 12-20 裁決：raw 無限期保留，Ed 說刪才刪；
七天沒用到→開機問一次）。掛在 boot_status.sh 尾，本體吞異常、exit 0。

依據 RAW-EVIDENCE-GOVERNANCE-v0.2-ed-ruling.md：
- 候選目錄＝登記檔 ~/.hermes/data/raw_evidence.jsonl（render_diag 寫入）；
  另掃 roots 檔（預設 ~/Rebuild202612）下名為 raw∕raw-*∕raw_* 的目錄兜底。
- last_used＝目錄內檔 mtime 最大值（近似值：寫入∕再生成會更新；純閱讀
  不會碰檔案時間，文件已註明此近似）。
- 問過之後（state 檔記錄）七天內不再重複問；Ed 回覆由 H 後續處理。
- DRY=1 只印不發。無事項＝靜默。
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import time

DAYS = 7
DST = "telegram:6492216968"
# 三個路徑皆可由環境覆寫（測試∕遷移用）；登記檔與 render_diag 同名變數。
REGISTRY = os.path.expanduser(os.environ.get(
    "RAW_EVIDENCE_REGISTRY", "~/.hermes/data/raw_evidence.jsonl"))
STATE = os.path.expanduser(os.environ.get(
    "RAW_EVICT_STATE", "~/.hermes/data/raw_evict_state.json"))
ROOTS = os.path.expanduser(os.environ.get(
    "RAW_EVICT_ROOTS", "~/.hermes/data/raw_evict_roots.txt"))
DEFAULT_ROOTS = [os.path.expanduser(
    os.environ.get("RAW_EVICT_DEFAULT_ROOT", "~/Rebuild202612"))]


def candidates():
    dirs = set()
    try:
        with open(REGISTRY, encoding="utf-8") as fp:
            for line in fp:
                try:
                    d = json.loads(line).get("dir")
                except ValueError:
                    continue
                if d and os.path.isdir(d):
                    dirs.add(d)
    except FileNotFoundError:
        pass
    roots = DEFAULT_ROOTS
    try:
        with open(ROOTS, encoding="utf-8") as fp:
            roots = [l.strip() for l in fp if l.strip()] or DEFAULT_ROOTS
    except FileNotFoundError:
        pass
    for root in roots:
        for pat in ("raw", "raw-*", "raw_*", "*/raw", "*/raw-*", "*/*/raw"):
            for d in glob.glob(os.path.join(root, pat)):
                if os.path.isdir(d) and any(f.startswith("render_")
                                            for f in os.listdir(d)):
                    dirs.add(d)
    return sorted(dirs)


def last_used(d):
    newest = os.path.getmtime(d)
    for name in os.listdir(d):
        try:
            newest = max(newest, os.path.getmtime(os.path.join(d, name)))
        except OSError:
            pass
    return newest


def main():
    try:
        state = json.load(open(STATE, encoding="utf-8"))
    except (OSError, ValueError):
        state = {}
    now = time.time()
    stale = []
    for d in candidates():
        lu = last_used(d)
        if now - lu < DAYS * 86400:
            continue
        asked = state.get(d, {}).get("asked_ts", 0)
        if now - asked < DAYS * 86400:
            continue  # 七天前問過還是不動 → 沉默，等 Ed 主動講
        size = sum(os.path.getsize(os.path.join(d, f))
                   for f in os.listdir(d)
                   if os.path.isfile(os.path.join(d, f)))
        stale.append((d, lu, size))
    if not stale:
        print("NOTHING_TO_ASK")
        return 0
    lines = [f"🗂 原始產物已超過 {DAYS} 天沒用到（回「全留」或逐條「刪N」；"
             "沒表態前都會留著）："]
    for i, (d, lu, size) in enumerate(stale, 1):
        lines.append(f"{i}. {d}（最後使用 {time.strftime('%m-%d %H:%M', time.localtime(lu))}，{size // 1024} KiB）")
    msg = "\n".join(lines)
    print(msg)
    if os.environ.get("DRY") != "1":
        for d, _, _ in stale:
            state[d] = {"asked_ts": now}
        tmp = STATE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fp:
            json.dump(state, fp, ensure_ascii=False)
        os.replace(tmp, STATE)
        hermes = shutil.which("hermes") or os.path.expanduser(
            "~/.local/bin/hermes")
        subprocess.run([hermes, "send", "-t", DST],
                       input=msg.encode("utf-8"), timeout=60)
    return 0


if __name__ == "__main__":
    try:
        rc = main()
    except SystemExit:
        raise
    except BaseException as exc:  # noqa: BLE001 — 看門狗永不拖垮開機
        print(f"raw_evict_watch swallowed: {exc!r}", file=sys.stderr)
        rc = 0
    sys.exit(rc)
