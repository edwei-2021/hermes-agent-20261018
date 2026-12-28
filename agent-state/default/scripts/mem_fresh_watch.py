#!/usr/bin/env python3
"""記憶新鮮度看門狗（Ed 12-20：一週以上沒用過的記憶條目，開機時問我要不要留）。

每日開機由 boot_status.sh 尾部呼叫。邏輯：
  1. 讀 default 記憶 MEMORY.md，按 § 切條目。
  2. 每條目找「最後活動證據」：條文引用的工作目錄 mtime（取樹內 2 層內
     最新檔案）、runlog.jsonl 該任務最新時間、條文自報日期標記（MM-DD）。
  3. 規則∕教訓∕路由∕政策類條目＝常駐守則，永不提問（PROTECTED）。
  4. 有證據且全部超過 7 天 → 列單問 Ed（TG Home DM 6492216968）。
無可問事項＝靜默（不發任何訊息）。本腳本永不影響開機：一切異常吞掉。
除錯：MEM_FRESH_DRY=1 只印不發。
"""
import datetime as dt
import os
import re
import subprocess
import sys

MEM_FILE = os.path.expanduser("~/.hermes/memories/MEMORY.md")
RUNLOG = os.path.expanduser("~/.hermes/data/runlog.jsonl")
ACK_FILE = os.path.expanduser("~/.hermes/data/mem_fresh_ack.json")
ACK_TTL_DAYS = 30  # Ed 回「留」之後，同一條目這個天數內不再提問
DST = "telegram:6492216968"
DAYS = 7
DRY = os.environ.get("MEM_FRESH_DRY") == "1"

# 常駐守則類：永不提問（與任務新鮮度無關）
PROTECTED = ("規則", "教訓", "政策", "通知", "遮罩", "白名單", "路由",
             "積壓", "執行賬", "開機看門狗", "優先")

# 任務目錄證據源：(目錄, 遞迴深度)。深度 0＝只看頂層檔案（ drvfs 上
# walk 進大量檔案的子目錄會卡死，Ed 12-25 教訓）。
TASK_DIRS = [
    ("~/Task3", 2), ("~/Task4", 2), ("~/Task5", 2), ("~/HouseDB", 2),
    ("~/HousePurchase", 2), ("~/CryptoResearch", 2), ("~/Rebuild202612", 2),
    ("~/CommonTasks", 2), ("~/共同任務A", 2), ("~/ProjectReview", 2),
    ("~/TaskUpdate1210", 2), ("~/Task2", 2), ("~/Task1", 2),
    # housedb 爬蟲寫 D 碟 DB，本機目錄 mtime 不動 → 誤報（Ed 12-25 教訓）
    ("/mnt/d/h-data/housedb", 0),
]


def dir_last_modified(path: str, cap_depth: int = 2) -> float:
    """目錄 mtime＝樹內（含 2 層）最新檔案時間；不存在回 0。"""
    root = os.path.expanduser(path)
    if not os.path.isdir(root):
        return 0.0
    best = os.path.getmtime(root)
    base_depth = root.rstrip("/").count("/")
    for dirp, dirnames, filenames in os.walk(root):
        depth = dirp.rstrip("/").count("/") - base_depth
        if depth >= cap_depth:
            dirnames[:] = []
        for f in filenames:
            try:
                m = os.path.getmtime(os.path.join(dirp, f))
            except OSError:
                continue
            if m > best:
                best = m
    return best


def runlog_last() -> dict:
    """任務名 → 最新 runlog 時間（epoch）。"""
    out = {}
    try:
        with open(RUNLOG, encoding="utf-8") as fh:
            for line in fh:
                try:
                    import json
                    j = json.loads(line)
                    t = dt.datetime.fromisoformat(j["ts"]).timestamp()
                except Exception:
                    continue
                k = str(j.get("task", ""))
                if t > out.get(k, 0):
                    out[k] = t
    except OSError:
        pass
    return out


def entry_signals(entry: str, runlog: dict) -> list:
    """條文引用的證據時間列（epoch）。找不到任何證據＝回空列（不提問）。"""
    sigs = []
    for d, depth in TASK_DIRS:
        name = d.rstrip("/").split("/")[-1]
        if name in entry or d in entry:
            sigs.append(dir_last_modified(d, depth))
    for task, t in runlog.items():
        if task and re.search(rf"(?<![0-9A-Za-z]){re.escape(task)}(?![0-9A-Za-z])",
                              entry):
            sigs.append(t)
    return sigs


def acks_load() -> dict:
    try:
        import json
        with open(ACK_FILE, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {}


def ack_key(entry: str) -> str:
    import hashlib
    return hashlib.sha1(
        re.sub(r"\s+", " ", entry).encode("utf-8")).hexdigest()[:16]


def main() -> int:
    text = open(MEM_FILE, encoding="utf-8").read()
    entries = [e.strip() for e in text.split("§") if e.strip()]
    runlog = runlog_last()
    stale = []
    cutoff = dt.datetime.now().timestamp() - DAYS * 86400
    for e in entries:
        if any(k in e for k in PROTECTED):
            continue
        sigs = [s for s in entry_signals(e, runlog) if s > 0]
        if not sigs:
            continue  # 無任務證據＝不動（常駐類∕無法判定的不提問）
        last = max(sigs)
        if last < cutoff:
            when = dt.datetime.fromtimestamp(last).strftime("%m/%d")
            head = re.sub(r"\s+", " ", e)[:72]
            stale.append((when, head, ack_key(e)))
    # MEM_FRESH_ACK=1：Ed 回「留」後由 agent 執行，寫入冷卻（30 天不再問）
    if os.environ.get("MEM_FRESH_ACK") == "1":
        import json
        acks = acks_load()
        now = dt.datetime.now().isoformat(timespec="seconds")
        for _, _, k in stale:
            acks[k] = now
        with open(ACK_FILE, "w", encoding="utf-8") as fh:
            json.dump(acks, fh, ensure_ascii=False, indent=1)
        print(f"ACKED {len(stale)} entries")
        return 0
    acks = acks_load()
    ack_cut = dt.datetime.now().timestamp() - ACK_TTL_DAYS * 86400
    stale = [(w, h) for w, h, k in stale
             if dt.datetime.fromisoformat(acks.get(k, "2000-01-01")).timestamp()
             < ack_cut]
    if not stale:
        print("NOTHING_TO_ASK")
        return 0
    lines = [f"🧠 記憶新鮮度（{len(stale)} 條已超過 {DAYS} 天沒動過，"
             "回「全留」或逐條「刪N」）："]
    for i, (when, head) in enumerate(stale, 1):
        lines.append(f"{i}. （最後活動 {when}）{head}…")
    msg = "\n".join(lines)
    print(msg)
    if not DRY:
        # systemd PATH 沒有 ~/.local/bin（記憶教訓）→ 絕對路徑兜底。
        import shutil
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
        print(f"mem_fresh_watch swallowed: {exc!r}", file=sys.stderr)
        rc = 0
    sys.exit(rc)
