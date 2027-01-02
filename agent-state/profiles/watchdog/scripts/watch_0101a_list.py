#!/usr/bin/env python3
# 0101A 信義銷售列表腿 watchdog（Ed 01-01 令：自己設定、不要偷懶）
# 靜音＝不發訊息；有狀況才 stdout（經 tgwrap → TG 房地產群）
# 管四件事：死程重啟｜卡關(8分無新頁)重啟｜空殼率>10% 降速回落｜掃完結案通知
import glob, gzip, json, os, re, subprocess, time
from pathlib import Path

RAW = Path("/mnt/d/h-data/raw/sinyilist/20270101")
TASK = Path.home() / "Task0101A"
STATE = TASK / ".wd_0101a_state.json"
PY = str(Path.home() / "Rebuild202612/hermes-egressd/.venv/bin/python")
SCRIPT = str(TASK / "fetch_list_sinyi_0101a.py")
POLICY = Path.home() / "Rebuild202612/hermes-egressd/policy/buckets.yaml"
TARGET_PAGES = 855   # 站方宣告 15375 件 ÷ 18/頁

st = {"restarts": [], "shell_alert_ts": 0, "stall_alert_ts": 0, "done_notified": False,
      "speed_reverted": False}
if STATE.exists():
    try:
        st.update(json.loads(STATE.read_text()))
    except Exception:
        pass

def save():
    STATE.write_text(json.dumps(st, ensure_ascii=False))

pages = len(glob.glob(str(RAW / "p*.html.gz")))
proc = subprocess.run(["pgrep", "-fc", "fetch_list_sinyi_0101a.py"],
                      capture_output=True, text=True)
alive = proc.stdout.strip() not in ("", "0")
newest_age = None
fs = glob.glob(str(RAW / "p*.html.gz"))
if fs:
    newest_age = time.time() - max(os.path.getmtime(f) for f in fs)

def restart(why):
    subprocess.Popen(
        ["setsid", "bash", "-c",
         f"cd {TASK} && nohup {PY} {SCRIPT} --max-pages 860 >> list_leg_wd.log 2>&1 &"],
        start_new_session=True)
    st["restarts"].append([time.time(), why])
    st["restarts"] = [r for r in st["restarts"] if time.time() - r[0] < 7200]

msgs = []
# 1) 結案
if pages >= TARGET_PAGES and not alive:
    if not st["done_notified"]:
        n = sum(1 for _ in open(TASK / "sinyi_list.jsonl", encoding="utf-8"))
        msgs.append(f"0101A  watchdog：信義銷售列表掃完 {pages} 頁／{n} 件，"
                    f"進入圈選與邊界複核。")
        st["done_notified"] = True
# 2) 空殼率降速（新30頁解壓<150KB 超過10%）
elif pages > 30 and not st["speed_reverted"]:
    recent = sorted(glob.glob(str(RAW / "p*.html.gz")),
                    key=lambda f: int(re.search(r"p(\d+)", os.path.basename(f)).group(1)))[-30:]
    shells = 0
    for f in recent:
        try:
            if len(gzip.open(f, "rb").read()) < 150_000:
                shells += 1
        except Exception:
            pass
    if shells > 3 and time.time() - st["shell_alert_ts"] > 1800:
        txt = POLICY.read_text(encoding="utf-8")
        if "rate_per_min: 7" in txt:
            txt = (txt.replace("rate_per_min: 7", "rate_per_min: 5")
                      .replace("min_gap_s: 6 ", "min_gap_s: 8 ")
                      .replace("gap_jitter_s: 4 ", "gap_jitter_s: 8 "))
            POLICY.write_text(txt, encoding="utf-8")
        st["speed_reverted"] = True
        st["shell_alert_ts"] = time.time()
        msgs.append(f"0101A  watchdog：近30頁空殼 {shells} 頁(>10%)，"
                    f"桶節拍已回落 5/分＋間隔8s（12-28 保守值）。")
# 3) 死程重啟（未達結案條件）
elif not alive and pages < TARGET_PAGES:
    if len(st["restarts"]) >= 5:
        msgs.append("0101A  watchdog：2小時內已重啟5次仍停，停手待人工。")
    else:
        restart("proc-dead")
        msgs.append(f"0101A  watchdog：列表腿進程掉了（{pages} 頁），已重啟續抓。")
# 4) 卡關重啟（活程但 8 分鐘無新頁）
elif alive and newest_age is not None and newest_age > 480:
    if len(st["restarts"]) >= 5:
        msgs.append("0101A  watchdog：連續卡關重啟達上限，停手待人工。")
    elif time.time() - st["stall_alert_ts"] > 900:
        subprocess.run(["pkill", "-f", "fetch_list_sinyi_0101a.py"])
        time.sleep(3)
        restart("stalled")
        st["stall_alert_ts"] = time.time()
        msgs.append(f"0101A  watchdog：列表腿卡關（{int(newest_age/60)} 分無新頁，"
                    f"{pages} 頁），已重啟續抓。")

save()
if msgs:
    print("\n".join(msgs))
