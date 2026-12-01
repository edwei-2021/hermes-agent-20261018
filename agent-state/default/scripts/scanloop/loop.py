#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scanloop v1.6 — 開機驅動／到期制循環掃描引擎
tick: 選一個到期任務跑；無到期任務→休眠並發當日摘要（每日僅一則）。
狀態常駐 ~/.hermes/data/scanloop/state.json（非scratch），重開機續跑。
手動: loop.py wake   喚醒補掃（單日最多 max_rounds_per_day 輪）
      loop.py status 查看佇列
"""
import json, os, sys, time, subprocess, datetime as dt, fcntl, shutil

HOME = os.path.expanduser("~")
DATA = os.path.join(HOME, ".hermes/data/scanloop")
CFG = json.load(open(os.path.join(HOME, ".hermes/scripts/scanloop/config.json"), encoding="utf-8"))
STATE_F = os.path.join(DATA, "state.json")
LOCK_F = os.path.join(DATA, ".tick.lock")
BUSY_F = os.path.join(DATA, "busy")
PAUSE_LOG = os.path.join(DATA, "paused.log")
RUNLOG = os.path.join(HOME, ".hermes/data/runlog.jsonl")
LOG_D = os.path.join(DATA, "logs")
os.makedirs(LOG_D, exist_ok=True)
SUMMARY_CMD = os.path.join(HOME, ".hermes/scripts/scanloop/notify.sh")

def day_key(now):
    d = now - dt.timedelta(hours=CFG["day_start_hour"])
    return d.strftime("%Y-%m-%d")

def load_state():
    if os.path.exists(STATE_F):
        return json.load(open(STATE_F, encoding="utf-8"))
    return {"day": None, "round": 0, "tasks": {}, "host_used": {}, "dormant": False, "notified_day": None}

def save_state(st):
    tmp = STATE_F + ".tmp"
    json.dump(st, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, STATE_F)

def tstat(st, tid):
    return st["tasks"].setdefault(tid, {"last_start": 0, "last_success": 0, "fails": 0, "skipped_day": None})

def busy_now(now):
    """回傳進行中的新任務名（有則循環延後未執行部分）。來源1: busy 標記檔；來源2: runlog 未收口的 start。"""
    if os.path.exists(BUSY_F):
        name = open(BUSY_F, encoding="utf-8").read().strip() or "手動任務"
        age_h = (now.timestamp() - os.path.getmtime(BUSY_F)) / 3600
        if age_h < 12:
            return name
        return name + "(標記已超時，手動 idle 可解)" if age_h < 24 else None
    if not os.path.exists(RUNLOG):
        return None
    open_tasks = {}
    cutoff = now.timestamp() - 8 * 3600
    try:
        with open(RUNLOG, encoding="utf-8") as f:
            f.seek(max(0, os.path.getsize(RUNLOG) - 200000))
            for line in f:
                try:
                    e = json.loads(line)
                except json.JSONDecodeError:
                    continue
                t = e.get("task", "")
                if t.startswith("scanloop"):
                    continue
                if e.get("phase") == "start" and e.get("ts", "") and dt.datetime.fromisoformat(e["ts"]).timestamp() > cutoff:
                    open_tasks[t] = e["ts"]
                elif e.get("phase") == "end":
                    open_tasks.pop(t, None)
    except OSError:
        return None
    if open_tasks:
        return sorted(open_tasks.items())[-1][0]
    return None

def note(msg, now):
    with open(PAUSE_LOG, "a", encoding="utf-8") as f:
        f.write(f"{now.isoformat(timespec='seconds')} {msg}\n")

def pick_tasks(st, now, busy_hosts):
    dk = day_key(now)
    daily, weekly = [], []
    for c in CFG["tasks"]:
        if not c.get("enabled", True):
            continue
        ts = tstat(st, c["id"])
        if ts.get("skipped_day") == dk:
            continue
        interval = c["interval_h"] * 3600
        age = now.timestamp() - ts["last_success"] if ts["last_success"] else 1e12
        if age < interval:
            continue
        wd = c.get("weekday")
        if wd is not None and now.weekday() != wd:
            continue
        item = (c, ts, age)
        (weekly if wd is not None or interval >= 100 * 3600 else daily).append(item)
    chosen, hosts = [], set(busy_hosts)
    for pool in (daily, weekly):
        if pool is weekly and daily:
            break  # 週掃錯峰：日掃佇列清空才跑（各站可並行一支週掃）
        for c, ts, age in pool:
            host = c["host"]
            if host in hosts:
                continue  # 同主機同時僅一支腳本
            used = st["host_used"].get(dk, {}).get(host, 0)
            if used + c["est_req"] > CFG["hosts"][host]["daily_cap"]:
                continue
            dense = age > (c["interval_h"] + CFG["dense_overdue_h"]) * 3600 or ts["last_success"] == 0
            chosen.append((c, dense))
            hosts.add(host)
    return chosen

def migrate_running(st):
    r = st.get("running")
    if r and "id" in r:  # 舊單槽格式 → 每主機一槽
        host = next((x["host"] for x in CFG["tasks"] if x["id"] == r["id"]), "591")
        r["host"] = host
        st["running"] = {host: r}
    elif not r:
        st["running"] = {}
    return st["running"]

def alive_slots(st):
    out = {}
    for host, p in migrate_running(st).items():
        try:
            os.kill(p["pid"], 0)
            out[host] = p
        except (OSError, TypeError):
            pass
    return out

def finish(st, p, rc, now):
    dk = p["day"]
    ts = tstat(st, p["id"])
    st["running"] = migrate_running(st)
    st["running"].pop(p["host"], None)
    rcf = p.get("rcfile")
    if rcf and os.path.exists(rcf):
        try:
            rc = int(open(rcf).read().strip())
        except ValueError:
            pass
    st.setdefault("rc_history", []).append({"id": p["id"], "rc": rc, "at": now.isoformat(timespec="seconds"), "dense": p["dense"]})
    st["rc_history"] = st["rc_history"][-200:]
    hu = st["host_used"].setdefault(dk, {})
    c = next(x for x in CFG["tasks"] if x["id"] == p["id"])
    if rc == 0:
        ts["last_success"] = now.timestamp()
        ts["fails"] = 0
        hu[c["host"]] = hu.get(c["host"], 0) + c["est_req"]
    else:
        ts["fails"] += 1
        if ts["fails"] >= 3:
            ts["skipped_day"] = dk
            ts["fails"] = 0
    save_state(st)

def summary(st, now):
    dk = st["day"]
    lines = [f"[掃描循環] {dk} 第{st['round']}輪完成"]
    for c in CFG["tasks"]:
        if not c.get("enabled", True):
            continue
        ts = tstat(st, c["id"])
        if not ts["last_success"]:
            lines.append(f"  {c['id']}: 未執行")
            continue
        age_h = (now.timestamp() - ts["last_success"]) / 3600
        lines.append(f"  {c['id']}: {age_h:.1f}h前")
    hu = st["host_used"].get(dk, {})
    lines.append("  請求量: " + " ".join(f"{k}={v}" for k, v in hu.items()))
    msg = "\n".join(lines)
    try:
        subprocess.run([SUMMARY_CMD, msg], timeout=120)
    except Exception:
        pass
    return msg

def cmd_tick():
    os.makedirs(DATA, exist_ok=True)
    lk = open(LOCK_F, "w")
    try:
        fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return
    now = dt.datetime.now()
    st = load_state()
    dk = day_key(now)
    if st["day"] != dk:
        st["day"] = dk
        st["round"] = min(st.get("round", 0) + 1, CFG["max_rounds_per_day"]) if st.get("round_today_done") == dk and st.get("round", 0) else 1
        st["dormant"] = False
        st["round_today_done"] = None
        for ts in st["tasks"].values():
            ts["skipped_day"] = None
    slots = alive_slots(st)
    for host, p in list(migrate_running(st).items()):
        if host in slots:
            if now.timestamp() - p["started"] > CFG["task_max_secs"]:
                try:
                    os.killpg(os.getpgid(p["pid"]), 15)
                except OSError:
                    pass
                finish(st, p, -15, now)
        else:
            finish(st, p, -9, now)  # 死掉的 pid：結算 rc（rcfile 有就讀真值）
    slots = alive_slots(st)
    # --- 新任務插隊：有手動任務進行中 → 記錄進度、延後佇列未執行部分 ---
    busy = busy_now(now)
    if busy:
        if not st.get("dormant") and st.get("paused_for") != busy:
            done = sum(1 for c in CFG["tasks"] if c.get("enabled", True) and tstat(st, c["id"])["last_success"] and (now.timestamp() - tstat(st, c["id"])["last_success"]) < c["interval_h"] * 3600)
            note(f"PAUSE for 「{busy}」；本輪已完成 {done} 項，其餘延後（進行中 {len(slots)} 支跑完不接新）", now)
            st["paused_for"] = busy
            save_state(st)
        return
    if st.get("paused_for"):
        note(f"RESUME（「{st['paused_for']}」已結束，續跑本輪未執行部分）", now)
        st["paused_for"] = None
        save_state(st)
    if st.get("dormant"):
        return  # Ed 11-23：一日一輪完整掃完即收，當日不再起新輪（手動 wake/more 另計）
    chosen = pick_tasks(st, now, slots.keys())
    if not chosen:
        if not slots:
            # Ed 11-23：收輪＝今日（至隔天4AM前）該掃的從頭到尾都掃完；今日尚有任務會到期就保持清醒等它
            roll = (now + dt.timedelta(days=1)) if now.hour >= 4 else now
            roll = roll.replace(hour=4, minute=0, second=0, microsecond=0)
            pending = any(
                c.get("enabled", True)
                and tstat(st, c["id"]).get("skipped_day") != dk
                and (c.get("weekday") is None or c.get("weekday") == now.weekday())
                and (tstat(st, c["id"])["last_success"] == 0
                     or tstat(st, c["id"])["last_success"] + c["interval_h"] * 3600 <= roll.timestamp())
                for c in CFG["tasks"])
            if not pending:
                st["dormant"] = True
                if st.get("notified_day") != dk:
                    summary(st, now)
                    st["notified_day"] = dk
        save_state(st)
        return
    for c, dense in chosen:
        logf = os.path.join(LOG_D, f"{c['id']}-{now.strftime('%m%d-%H%M')}.log")
        rcf = logf + ".rc"
        env = dict(os.environ, SCANLOOP_DENSE="1" if dense else "0", BH_AGENT_WORKSPACE=DATA)
        p = subprocess.Popen(["bash", "-c", f"{c['cmd']}; echo $? > {rcf}"], stdout=open(logf, "w"), stderr=subprocess.STDOUT,
                             start_new_session=True, env=env)
        st["running"][c["host"]] = {"id": c["id"], "host": c["host"], "pid": p.pid, "started": now.timestamp(),
                                    "day": dk, "dense": dense, "log": logf, "rcfile": rcf, "pgid": p.pid}
        ts = tstat(st, c["id"])
        ts["last_start"] = now.timestamp()
        print(f"start {c['id']} @{c['host']} dense={dense} log={logf}")
    save_state(st)

def cmd_more(ids=None):
    now = dt.datetime.now()
    st = load_state()
    dk = day_key(now)
    if st.get("dormant"):
        if st.get("round", 0) >= CFG["max_rounds_per_day"]:
            print(f"已達單日上限 {CFG['max_rounds_per_day']} 輪，今日不再補掃")
            return
        st["dormant"] = False
        st["round"] = st.get("round", 1) + 1
        st["round_today_done"] = None
        print(f"wake: 第{st['round']}輪")
    ids = None if ids == ["all"] else ids
    n = 0
    for c in CFG["tasks"]:
        if ids and c["id"] not in ids:
            continue
        ts = tstat(st, c["id"])
        ts["last_success"] = 0
        ts["fails"] = 0
        ts["skipped_day"] = None
        n += 1
    st["day"] = dk
    save_state(st)
    print(f"queued {n}")

def cmd_busy(name):
    open(BUSY_F, "w", encoding="utf-8").write(name or "手動任務")
    print(f"busy marked: {name}")

def cmd_idle():
    if os.path.exists(BUSY_F):
        os.remove(BUSY_F)
        print("idle")
    else:
        print("idle (無標記)")

def cmd_status():
    now = dt.datetime.now()
    st = load_state()
    slots = alive_slots(st)
    print(f"day={st.get('day')} round={st.get('round')} dormant={st.get('dormant')} paused_for={st.get('paused_for')} "
          f"host_used={st.get('host_used', {}).get(st.get('day'), {})}")
    if slots:
        print("running: " + " | ".join(f"{p['id']}@{h} pid={p['pid']}{' dense' if p['dense'] else ''}" for h, p in slots.items()))
    else:
        print("running: none")
    for c in CFG["tasks"]:
        if not c.get("enabled", True):
            print(f"  {c['id']:12s} off")
            continue
        ts = tstat(st, c["id"])
        age = (now.timestamp() - ts["last_success"]) / 3600 if ts["last_success"] else None
        due_h = c["interval_h"]
        s = "DUE" if age is None or age >= due_h else "ok "
        print(f"  {c['id']:12s} {s} age={'--' if age is None else f'{age:.1f}h'}/{due_h}h fails={ts['fails']}")

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "tick"
    if cmd == "tick":
        cmd_tick()
    elif cmd == "wake":
        cmd_more(sys.argv[2:])
    elif cmd == "more":
        cmd_more(sys.argv[2:])
    elif cmd == "busy":
        cmd_busy(" ".join(sys.argv[2:]) or "手動任務")
    elif cmd == "idle":
        cmd_idle()
    elif cmd == "status":
        cmd_status()
    else:
        print("usage: loop.py [tick|wake [ids..]|more [ids..|all]|busy [名稱]|idle|status]")
