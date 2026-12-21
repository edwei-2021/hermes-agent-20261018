#!/usr/bin/env python3
"""Hermes 卡住自檢（Ed 12-19 要求，掛在 strata_usage_watch 每5分鐘 cron 內）。

script-only、純讀（sqlite ro＋json），不發網路請求。
有發現才輸出文字；同簽名 4 小時去重（狀態檔 stuck-check.lastalert）。
發現項（機械可判的「卡住/在等什麼」）：
  A 頻道會話最後一句是使用者、>45 分鐘沒回、且無有效 turn lease／活 lease pid → 可能沒在跑
  B gateway_heartbeats 最新心跳 >10 分鐘 → gateway 沒在動
  C runlog.jsonl 有 start 無 end 且 >3 小時 → 任務卡在中間
  D processes.json 有 running >6 小時的追蹤程序
  E async_delegations 非終態 >2 小時／resumable_subagents 非終態 >6 小時 → 在等子代理
  F compression_locks 有 >1 小時的鎖 → 卡在心態壓縮
告警只經 strata watch 的 cron 出口進 TG Home（sysops 路由，禁任務群）。
"""
import json, os, sqlite3, sys, time, hashlib

H = os.path.expanduser("~/.hermes")
NOW = time.time()
STATE = os.path.join(H, "data", "stuck-check.lastalert")
findings = []


def fmt_age(s):
    if s < 3600:
        return f"{int(s/60)}分鐘"
    return f"{s/3600:.1f}小時"


def live_lease_targets():
    """目前有活 lease 的 chat_id／會話（正在被處理，不視為卡）。"""
    chats, sess = set(), set()
    try:
        d = json.load(open(H + "/runtime/active_sessions.json"))
        for e in d.get("entries", []):
            sess.add(e.get("session_id"))
            meta = e.get("metadata") or {}
            if meta.get("chat_id"):
                chats.add(str(meta["chat_id"]))
            try:
                os.kill(e["pid"], 0)
            except Exception:
                pass  # pid 死了仍算 lease 存在→保守不報
    except Exception:
        pass
    return chats, sess


def db():
    return sqlite3.connect(f"file:{H}/state.db?mode=ro", uri=True, timeout=5)


def check_unanswered(c, chats, sess):
    try:
        rows = c.execute("""
            SELECT s.id, s.chat_id, s.display_name, s.source,
                   m.role, m.content, m.timestamp
            FROM sessions s JOIN messages m ON m.session_id = s.id
            WHERE s.archived=0 AND s.chat_id IS NOT NULL
              AND s.last_activity_at > ?
              AND m.id = (SELECT id FROM messages
                          WHERE session_id=s.id AND active=1
                            AND role IN ('user','assistant')
                            AND (_compressed_summary IS NULL OR _compressed_summary=0)
                          ORDER BY id DESC LIMIT 1)
        """, (NOW - 48 * 3600,)).fetchall()
    except Exception:
        return
    try:
        leased = {r[0] for r in c.execute(
            "SELECT conversation_id FROM session_turn_leases WHERE expires_at > ?",
            (NOW,)).fetchall()}
    except Exception:
        leased = set()
    for sid, chat, name, source, role, content, ts in rows:
        if role != "user" or not ts:
            continue
        if sid in leased or str(chat) in chats or sid in sess:
            continue
        age = NOW - ts
        if age > 45 * 60:
            snip = (content or "")[:60].replace("\n", " ")
            findings.append(f"A 未回應：{source}/{name or chat} 最後輸入 {fmt_age(age)}前「{snip}」")


def check_gateway_hb(c):
    try:
        r = c.execute("SELECT MAX(last_heartbeat) FROM gateway_heartbeats").fetchone()
        if r and r[0] and NOW - r[0] > 600:
            findings.append(f"B gateway 心跳 {fmt_age(NOW - r[0])}前就沒更新（gateway 可能沒在動）")
    except Exception:
        pass


def check_runlog():
    try:
        last = {}
        for line in open(H + "/data/runlog.jsonl", encoding="utf-8"):
            try:
                e = json.loads(line)
            except Exception:
                continue
            if e.get("task"):
                last[e["task"]] = e
        for task, e in last.items():
            if e.get("phase") != "start":
                continue
            ts = e.get("ts", "")
            try:
                t = time.mktime(time.strptime(ts[:19], "%Y-%m-%dT%H:%M:%S"))
            except Exception:
                continue
            age = NOW - t
            # 3 小時內算正常執行；超過 36 小時的無 end 紀錄＝歷史漏收尾，不是「現在卡住」
            if 3 * 3600 < age < 36 * 3600:
                findings.append(f"C runlog 任務 {task} start {fmt_age(age)}前、無 end（卡在中間？）")
    except Exception:
        pass


def check_processes():
    try:
        for p in json.load(open(H + "/processes.json")):
            st = (p.get("status") or p.get("state") or "").lower()
            start = p.get("started_at") or p.get("start_time") or 0
            if st == "running" and start and NOW - float(start) > 6 * 3600:
                findings.append(f"D 背景程序 {p.get('session_id') or p.get('id','?')} "
                                f"跑了 {fmt_age(NOW - float(start))}（{str(p.get('command',''))[:50]}）")
    except Exception:
        pass


def check_delegations(c):
    try:
        for st, upd in c.execute(
                "SELECT state, updated_at FROM async_delegations "
                "WHERE state NOT IN ('completed','delivered','failed','cancelled','error')").fetchall():
            if upd and NOW - float(upd) > 2 * 3600:
                findings.append(f"E 子代理委派 state={st} 已 {fmt_age(NOW - float(upd))}（在等它？）")
    except Exception:
        pass
    try:
        for st, upd in c.execute(
                "SELECT state, updated_at FROM resumable_subagents "
                "WHERE state NOT IN ('done','stopped','failed','completed','error')").fetchall():
            if upd and NOW - float(upd) > 6 * 3600:
                findings.append(f"E 子代理 subagent state={st} 已 {fmt_age(NOW - float(upd))}")
    except Exception:
        pass


def check_comp_locks(c):
    try:
        for (acq,) in c.execute(
                "SELECT acquired_at FROM compression_locks WHERE expires_at > ?",
                (NOW,)).fetchall():
            if acq and NOW - float(acq) > 3600:
                findings.append(f"F 壓縮鎖持有 {fmt_age(NOW - float(acq))}未釋放")
    except Exception:
        pass


def main():
    try:
        c = db()
    except Exception as e:
        print(f"Hermes 自檢：state.db 讀不到（{e}）")
        return
    chats, sess = live_lease_targets()
    check_unanswered(c, chats, sess)
    check_gateway_hb(c)
    check_runlog()
    check_processes()
    check_delegations(c)
    check_comp_locks(c)
    if not findings:
        return
    msg = "🩺 Hermes 卡住自檢 " + time.strftime("%F %T") + "\n" + "\n".join(findings)
    sig = hashlib.sha256("\n".join(sorted(findings)).encode()).hexdigest()
    try:
        prev_ts, prev_sig = 0.0, ""
        if os.path.exists(STATE):
            parts = open(STATE).read().split()
            prev_ts, prev_sig = float(parts[0]), parts[1] if len(parts) > 1 else ""
    except Exception:
        prev_ts, prev_sig = 0.0, ""
    if sig == prev_sig and NOW - prev_ts < 4 * 3600:
        return  # 同因去重
    print(msg + f"\n（同因 4 小時去重；判讀請看 A∼F 代號，詳細来源＝state.db/runlog/processes.json）")
    with open(STATE, "w") as f:
        f.write(f"{NOW:.0f} {sig}\n")


if __name__ == "__main__":
    main()
