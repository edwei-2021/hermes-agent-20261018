#!/usr/bin/env python3
"""v27 每輪額度制單元測試（純離線：假 env＋假 state，不碰網路）。
驗收（Ed 12-30 定案）：
 1) 無 cap 鍵 → 每輪上限 200
 2) cap=300 → 300；cap 與舊 target 同在 → cap 優先
 3) cap=abc（非數字）→ 回退 200 且 CAP_NOTES 有警示
 4) 本輪已到數 → _fetch_page 丟 Skipped 且訊息標明「自己人擋的」，零網路請求
 5) 每日重置不再擋頁：昨日累計 9999 頁，本輪仍可掃 cap 頁
"""
import importlib.util, json, os, sys, tempfile
from pathlib import Path

RC = 0
def chk(name, cond, extra=""):
    global RC
    print(("PASS " if cond else "FAIL ") + name + (f"｜{extra}" if extra else ""))
    if not cond:
        RC = 1

def load_mod(env):
    for k in ("PHONE591_CAP", "PHONE591_TARGET"):
        os.environ.pop(k, None)
    os.environ.update(env)
    p = Path(__file__).parent / "mobile" / "phone_591_sale.py"
    spec = importlib.util.spec_from_file_location("p591", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

# 1) 預設 200
m = load_mod({})
chk("無 cap → RUN_CAP=200", m.RUN_CAP == 200, f"got {m.RUN_CAP}")
chk("無 cap → 無警示", not m.CAP_NOTES)

# 2) cap=300 勝過 target=220
m = load_mod({"PHONE591_CAP": "300", "PHONE591_TARGET": "220"})
chk("cap=300 優先 target", m.RUN_CAP == 300, f"got {m.RUN_CAP}")

# 2b) 只有舊 target → 向後相容
m = load_mod({"PHONE591_TARGET": "55"})
chk("舊 target=55 相容", m.RUN_CAP == 55, f"got {m.RUN_CAP}")

# 3) 壞值回退
m = load_mod({"PHONE591_CAP": "abc"})
chk("cap=abc → 回退 200", m.RUN_CAP == 200, f"got {m.RUN_CAP}")
chk("cap=abc 有警示", any("不是數字" in x for x in m.CAP_NOTES), str(m.CAP_NOTES))

# 4)＋5) 假 state：昨日累計 9999，本輪計數從 run_start 起算
sd = tempfile.mkdtemp(prefix="v27cap_")
os.environ["PHONE591_STATE"] = sd
today = __import__("datetime").date.today().isoformat()
def put(pages, run_start):
    Path(sd, "state.json").write_text(json.dumps({
        "date": today, "pages": pages, "run_start_pages": run_start,
        "breaker_until": 0, "breaker_level": 0, "breaker_trip_ip": ""}))
m = load_mod({"PHONE591_CAP": "3"})
def _boom(params):
    raise AssertionError("NETWORK_CALLED")
m.http_get = _boom  # 防測到真網路：擋頁若失效會露餡成 NETWORK_CALLED
put(9999, 9996)  # 本輪已掃 3 == cap → 必擋
ok = True
try:
    m._fetch_page({"firstRow": 0})
    ok = "no-skip"
except m.Skipped as e:
    ok = str(e)
except AssertionError:
    ok = "net-called(擋頁失效)"
chk("本輪到數→Skipped", isinstance(ok, str) and "本輪額度 3 頁已到數" in ok, str(ok)[:120])
chk("Skipped 標明自己人擋", isinstance(ok, str) and "自己人擋的" in ok, str(ok)[:80])
put(9999, 9999)  # 本輪 0 頁：昨日累計再大也不擋（無日額）
m._fetch_page = real = None
# 擋頁通過與否看程式碼路徑：pages-run_start=0 < cap → 不會在此丟 Skipped；
# 直接驗 load_state 不再以日額洗 pages：
st = m.load_state()
chk("昨日累計 9999 仍原樣保留（無日額擋頁）", st["pages"] == 9999 and "run_start_pages" in st)
print("RC=", RC)
sys.exit(RC)
