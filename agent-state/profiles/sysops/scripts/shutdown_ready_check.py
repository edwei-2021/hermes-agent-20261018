#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""關機就緒檢查：只看「活動證據」，不看設定表態。
紅=window 內有活的工作（中斷風險）；黃=關機期間會被跳過的排程／佇列非空；綠=可關。
用法: python3 shutdown_ready_check.py [--window 15] [--until 08:00] [--json]
判定依據（全部實測）:
  1) cron 各 profile 的輸出檔 mtime（最近真跑過=活）
  2) agent.log/gateway.log window 內 LLM/訊息活動
  3) strata-usage.log 最近推論活動
  4) 各 DB -wal mtime（正在寫帳）
  5) pending_messages 佇列（有東西等投遞=有未完工）
"""
import json, os, re, sys, glob, time, datetime as dt, subprocess

HOME = os.path.expanduser("~")
HER = os.path.join(HOME, ".hermes")
NOW = dt.datetime.now()

def arg(name, default=None):
    if name in sys.argv:
        return sys.argv[sys.argv.index(name) + 1]
    return default

def parse_fields(spec, lo, hi):
    vals = set()
    for part in spec.split(","):
        if "/" in part:
            base, step = part.split("/")
            step = int(step)
        else:
            base, step = part, 1
        if base == "*":
            r = range(lo, hi + 1, step)
        elif "-" in base:
            a, b = base.split("-")
            r = range(int(a), int(b) + 1, step)
        else:
            r = [int(base)]
        vals |= {v % (hi + 1) for v in r} if step == 1 and base == "*" else set(r)
    return vals

def cron_next(expr, after):
    m, H, D, Mo, W = expr.split()
    f_m = parse_fields(m, 0, 59); f_h = parse_fields(H, 0, 23)
    f_d = None if D == "*" else parse_fields(D, 1, 31)
    f_mo = None if Mo == "*" else parse_fields(Mo, 1, 12)
    f_w = None if W == "*" else {v % 7 for v in parse_fields(W, 0, 7)}
    t = after.replace(second=0, microsecond=0) + dt.timedelta(minutes=1)
    for _ in range(60 * 24 * 40):
        wd = (t.weekday() + 1) % 7  # cron: 0=Sun
        ok_dom = f_d is None or t.day in f_d
        ok_dow = f_w is None or wd in f_w
        day_ok = (ok_dom or ok_dow) if (f_d is not None and f_w is not None) else (ok_dom and ok_dow)
        if (t.minute in f_m and t.hour in f_h and day_ok
                and (f_mo is None or t.month in f_mo)):
            return t
        t += dt.timedelta(minutes=1)
    return None

def sched_info(j):
    s = j.get("schedule") or {}
    kind = s.get("kind")
    if kind == "cron":
        return ("cron", s.get("expr"), lambda: cron_next(s["expr"], NOW))
    if kind == "interval":
        mins = int(s.get("minutes", 60))
        return ("interval", f"every {mins}m", lambda: NOW + dt.timedelta(minutes=mins))
    if kind == "once":
        ra = s.get("run_at")
        def _once():
            if not ra:
                return None
            t = dt.datetime.fromisoformat(ra)
            if t.tzinfo:
                t = t.astimezone().replace(tzinfo=None)
            return t if t > NOW else None
        return ("once", ra, _once)
    return ("?", "?", lambda: None)

def load_jobs():
    jobs = []
    for f in [os.path.join(HER, "cron", "jobs.json")] + \
             glob.glob(os.path.join(HER, "profiles", "*", "cron", "jobs.json")):
        prof = "default" if "/profiles/" not in f else f.split("/profiles/")[1].split("/")[0]
        try:
            data = json.load(open(f))
        except Exception:
            continue
        if isinstance(data, dict):
            data = data.get("jobs", [])
        for j in data:
            if j.get("enabled", True):
                jobs.append((prof, j, f))
    return jobs

def output_last(jid, fpath):
    root = os.path.dirname(fpath)  # <prof>/cron/
    out = os.path.join(root, "output")
    last, lastf = 0.0, None
    d = os.path.join(out, jid)
    cands = glob.glob(os.path.join(d, "*")) + glob.glob(os.path.join(out, jid + "_*"))
    for c in cands:
        try:
            m = os.path.getmtime(c)
        except OSError:
            continue
        if m > last:
            last, lastf = m, c
    return (dt.datetime.fromtimestamp(last) if last else None)

def log_activity(win_start):
    hits = []
    pat = re.compile(r"(response ready|inbound message|Sending response|api_calls=|Turn ended)")
    for lg in [os.path.join(HER, "logs", "agent.log"), os.path.join(HER, "logs", "gateway.log")]:
        try:
            with open(lg, "rb") as fh:
                fh.seek(0, 2)
                sz = fh.tell(); fh.seek(max(0, sz - 200_000))
                tail = fh.read().decode("utf-8", "replace")
        except OSError:
            continue
        for line in tail.splitlines():
            if not pat.search(line):
                continue
            m = re.match(r"(202\d-\d\d-\d\d \d\d:\d\d:\d\d)", line)
            if m and dt.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S") >= win_start:
                who = "invest" if "invest" in line else ("line" if "line" in line.lower() else "tg/sys")
                kind = "inbound" if "inbound message" in line else "close"
                hits.append((dt.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S"), who, line.strip()[:90], kind))
    return hits

def strata_activity(win_start):
    try:
        with open(os.path.join(HER, "data", "strata-usage.log"), encoding="utf-8") as fh:
            lines = fh.readlines()[-5:]
    except OSError:
        return None
    for line in reversed(lines):
        m = re.match(r"(202\d-\d\d-\d\d \d\d:\d\d:\d\d)", line)
        if not m:
            continue
        ts = dt.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S")
        if ts >= win_start and "idle" not in line:
            return line.strip()[:120]
    return None

def db_activity(win_start):
    out = []
    cands = glob.glob(os.path.join(HER, "profiles", "*", "state.db-wal")) + \
            glob.glob(os.path.join(HER, "*.db-wal")) + \
            ["/mnt/d/h-data/housedb/houses.db-wal", "/mnt/d/h-data/housedb/houses.db-shm"]
    for p in cands:
        try:
            m = dt.datetime.fromtimestamp(os.path.getmtime(p))
        except OSError:
            continue
        if m >= win_start:
            out.append((p.replace(HOME, "~"), m))
    return out

def pending_backlog():
    n, msgs = 0, []
    for p in glob.glob(os.path.join(HER, "state", "pending_messages", "*")):
        try:
            if os.path.getsize(p) > 0:
                n += 1
                msgs.append(os.path.basename(p))
        except OSError:
            pass
    return n, msgs

def ledger_open():
    """執行賬配對（Ed 12-26 模型）：start/end 未配對＝工作還在飛（或 crash 沒收尾＝需強制停止標記）。"""
    open_by_task = {}
    try:
        with open(os.path.join(HER, "data", "runlog.jsonl"), encoding="utf-8") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                t, ph = r.get("task"), r.get("phase")
                if ph == "start":
                    open_by_task[t] = r
                elif ph == "end":
                    open_by_task.pop(t, None)
    except OSError:
        pass
    return list(open_by_task.values())

def main():
    until_hhmm = arg("--until", "08:00")
    wmin = int(arg("--window", "0"))
    self_tag = arg("--self", None)
    red, amber, info = [], [], []
    jobs = load_jobs()
    if not wmin:  # 推導：2×最短啟用間隔，下限15上限30
        intervals = [int((j.get("schedule") or {}).get("minutes", 10**9)) for _, j, _ in jobs
                     if (j.get("schedule") or {}).get("kind") == "interval"]
        wmin = max(15, min(30, 2 * (min(intervals) if intervals else 60)))
    win_start = NOW - dt.timedelta(minutes=wmin)
    h, mi = map(int, until_hhmm.split(":"))
    until = NOW.replace(hour=h, minute=mi, second=0, microsecond=0)
    if until <= NOW:
        until += dt.timedelta(days=1)

    for r in ledger_open():
        red.append(f"執行賬開帳未收: {r.get('task')} start {str(r.get('ts'))[:16]} by {r.get('by','?')[:40]} → 收尾(end)或強制停止")
    for prof, j, f in jobs:
        jid, name = j.get("id", "")[:12], j.get("name", "?")[:26]
        kind, desc, nx = sched_info(j)
        last = output_last(jid, f)
        if last and last >= win_start:
            age = (NOW - last).total_seconds() / 60
            if j.get("no_agent") and age >= 5:
                info.append(f"tick 近期完成(已自收尾): [{prof}] {name} 最後 {last:%H:%M:%S}")
            else:
                red.append(f"cron 剛跑過: [{prof}] {name} ({kind}:{desc}) 最後執行 {last:%H:%M:%S}")
        try:
            nxt = nx()
        except Exception as e:
            nxt = None
            info.append(f"next_run 計算失敗 [{prof}] {name}: {e}")
        if nxt and NOW < nxt <= until:
            tag = "once!跳過=漏跑需補" if kind == "once" else "會跳過(通常無害)"
            amber.append(f"[{prof}] {name} {nxt:%m-%d %H:%M} — {tag}")

    ev = log_activity(win_start)
    st = arg("--self", None)
    st = st.lower() if st else None
    nonself = [e for e in ev if not (st and st in e[2].lower())]
    last_in = max([e[0] for e in nonself if e[3] == "inbound"], default=None)
    last_close = max([e[0] for e in ev if e[3] == "close"], default=None)
    if last_in and (last_close is None or last_in > last_close):
        red.append(f"對話進行中（inbound {last_in:%H:%M:%S} 未見結束事件）")
    for ts, who, line, kind in nonself:
        if kind == "inbound" and last_in and ts == last_in:
            continue  # 已列為上方紅燈
        info.append(f"gateway 事件已收尾 {ts:%H:%M:%S} [{who}] {line}")
    s = strata_activity(win_start)
    if s:
        m = re.match(r"(202\d-\d\d-\d\d \d\d:\d\d:\d\d)", s)
        sts = dt.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S") if m else None
        if st and st in s.lower():
            info.append("strata(自檢流量): " + s)
        elif sts and last_close and sts <= last_close:
            info.append("strata(歸因已收尾對話): " + s)
        else:
            red.append("strata 推論中: " + s)
    for p, m in db_activity(win_start):
        info.append(f"DB wal 有觸碰: {p} mtime {m:%H:%M:%S}（weak 訊號：session GC 也會碰）")
    n, msgs = pending_backlog()
    if n:
        amber.append(f"pending_messages 佇列 {n} 檔非空: {', '.join(msgs[:5])}")

    red = sorted(set(red)); amber = sorted(set(amber))
    verdict = "紅燈：window 內有活動，先暫停來源再關" if red else \
              ("黃燈：可關，但有排程會被跳過（明細如下）" if amber else "綠燈：可關")
    print(f"== 關機就緒檢查 {NOW:%F %H:%M} (靜音窗 {wmin} 分鐘, 關機窗至今日/明日 {until_hhmm}) ==")
    for r in red: print("RED  ", r)
    for a in amber: print("AMBER", a)
    for i in sorted(set(info)): print("INFO ", i)
    if not red and not amber:
        print("GREEN 無活動、window 內無排程")
    print("結論:", verdict)
    if "--json" in sys.argv:
        print(json.dumps({"red": red, "amber": amber, "verdict": verdict,
                          "window_min": wmin, "until": until.isoformat()}, ensure_ascii=False))
    sys.exit(0 if not red else 1)

if __name__ == "__main__":
    main()
