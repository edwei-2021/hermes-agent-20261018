#!/data/data/com.termux/files/usr/bin/bash
# push_drop.sh — 上行通道：把最新交件檔＋狀態 push 進 591relay-drop repo（走 git over HTTPS）
# 由 run.sh 於掃描後呼叫；token 只讀 ~/.phone591/git_token（600），不入 URL/config。
set -uo pipefail
export GIT_TERMINAL_PROMPT=0   # v16：git 嚴禁互動要帳號密碼（一律走 token）
D="$(cd "$(dirname "$0")" && pwd)"
DROP="$HOME/.phone591/drop"
TK="$HOME/.phone591/git_token"
CRED="$HOME/.phone591/cred"
REPO="https://github.com/edwei-2021/591relay-drop.git"
[ -f "$TK" ] || { echo "[push] 無 git token，略過上行"; exit 0; }
# v23：憑證統一 store --file（與 run.sh 收指令、install clone 同一支）
if [ ! -f "$CRED" ] || [ "$TK" -nt "$CRED" ]; then
  printf 'https://oauth2:***@github.com\n' "$(cat "$TK")" > "$CRED"
  chmod 600 "$CRED"
fi
[ -d "$DROP/.git" ] || { echo "[push] drop repo 未 clone，略過上行"; exit 0; }
CRE=(-c credential.helper= -c "credential.helper=store --file=$CRED")

cd "$DROP"
git "${CRE[@]}" pull --rebase -q origin main 2>/dev/null || true

# 最新交件檔（run.sh 掃描後寫在 out/last_gz.txt）
LAST="$D/out/last_gz.txt"
if [ -f "$LAST" ]; then
  SRC="$(cat "$LAST")"
  if [ -f "$SRC" ]; then
    mkdir -p drop status
    cp "$SRC" "drop/$(basename "$SRC")"
    # 入庫即清，避免重複上行
    python3 - "$D" "$SRC" <<'PY'
import os, sys
d, src = sys.argv[1], sys.argv[2]
open(os.path.join(d, "out", "last_gz.txt"), "w").close()
try: os.remove(src)
except OSError: pass
PY
  fi
fi

# 探測檔（v10：城市/區探測結果，H 判讀用；隨上行清出）
for f in "$D"/out/probe-*.json; do
  [ -f "$f" ] || continue
  mkdir -p drop
  cp "$f" "drop/$(basename "$f")"
  rm -f "$f"
done

# 狀態檔（repo 對帳正典；v11：頁數以用量帳本為準，state 只是快取）
python3 - "$D" "status/status.json" <<'PY'
import json, os, sys, datetime
d, out = sys.argv[1], sys.argv[2]
sd = os.environ.get("PHONE591_STATE", os.path.expanduser("~/.phone591/state"))
try:
    st = json.load(open(os.path.join(sd, "state.json")))
except Exception:
    st = {}
today = datetime.datetime.now().strftime("%Y-%m-%d")
led = 0
try:
    for l in open(os.path.join(sd, "usage.jsonl")):
        try:
            if json.loads(l, strict=False).get("date") == today:
                led += 1
        except Exception:
            pass
except FileNotFoundError:
    pass
rows = 0
rp = os.path.join(d, "out", "rows-%s.jsonl" % datetime.datetime.now().strftime("%Y%m%d"))
if os.path.exists(rp):
    rows = sum(1 for _ in open(rp))
os.makedirs(os.path.dirname(out), exist_ok=True)
# v19：診斷三件組——指令來源、生效指令內容、本輪輸出尾聲（隨 status 上行，免截圖驗尸）
tail6 = ""
try:
    tail6 = "".join(open(os.path.join(d, "out", "last_run.txt")))[-1200:]
except Exception:
    pass
cmdsrc = ""
try:
    cmdsrc = open(os.path.join(sd, "cmdsrc.txt")).read().strip()
except Exception:
    pass
cmdtxt = ""
try:
    cmdtxt = open(os.path.expanduser("~/.phone591/drop/cmd/cmd.txt")).read()
except Exception:
    pass
json.dump({"device": os.environ.get("PHONE591_DEVICE", "phone-a"),
           "city": os.environ.get("PHONE591_CITY", "tp"),
           "ts_local": datetime.datetime.now().isoformat(timespec="seconds"),
           "date": st.get("date"),
           "pages_today": max(int(st.get("pages", 0) or 0), led),
           "pages_ledger": led,
           "rows_today": rows, "breaker_level": st.get("breaker_level", 0),
           "breaker_until": st.get("breaker_until", 0),
           "cmd_src": cmdsrc, "cmd_applied": cmdtxt,
           "last_run_tail": tail6},
          open(out, "w"), ensure_ascii=False, indent=1)
PY

# 用量帳本上行（Ed 12-25 令：repo 為正典，逐頁記日期時間／模式；留尾 4000 行）
UF="${PHONE591_STATE:-$HOME/.phone591/state}/usage.jsonl"
if [ -f "$UF" ]; then
  mkdir -p usage
  tail -n 4000 "$UF" > "usage/usage-${PHONE591_DEVICE:-phone-a}.jsonl"
fi

git add drop status usage
if git diff --cached --quiet; then echo "[push] 無新檔"; exit 0; fi
git -c user.name=phone-a -c user.email=phone-a@local commit -q -m "drop $(date -u +%Y%m%dT%H%M%SZ)"
git "${CRE[@]}" push -q origin HEAD:main && echo "[push] 上行完成" || echo "[push] push 失敗（下輪自動重試）"
