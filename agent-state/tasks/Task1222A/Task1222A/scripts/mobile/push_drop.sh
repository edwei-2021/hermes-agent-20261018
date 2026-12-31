#!/data/data/com.termux/files/usr/bin/bash
# push_drop.sh — 上行通道：把最新交件檔＋狀態 push 進 591relay-drop repo（走 git over HTTPS）
# 由 run.sh 於掃描後呼叫；token 只讀 ~/.phone591/git_token（600），不入 URL/config。
set -uo pipefail
export GIT_TERMINAL_PROMPT=0   # v16：git 嚴禁互動要帳號密碼（一律走 token）
D="$(cd "$(dirname "$0")" && pwd)"
DROP="$HOME/.phone591/drop"
TK="$HOME/.phone591/git_token"
REPO="https://github.com/edwei-2021/591relay-drop.git"
[ -f "$TK" ] || { echo "[push] 無 git token，略過上行"; exit 0; }
# v24：憑證檔作廢（v23 範本被遮罩層弄壞）；憑證統一 git_common.sh
source "$D/git_common.sh"
[ -d "$DROP/.git" ] || { echo "[push] drop repo 未 clone，略過上行"; exit 0; }

cd "$DROP"
# v25：rebase 不再放在髒工作區時點、不再 || true 吞錯。順序＝打包→commit→
# rebase（乾淨樹才保證成功）→push。舊版 line16 在髒工作區 rebase 靜默失敗，
# 本機 cmd commit 一進 remote 就永遠 non-fast-forward（12-29/12-30 兩輪實據）。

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

# 詳情批次（v29：detail-*.jsonl.gz 含 raw gz_b64；上行後清出，斷點在 state 不在 out）
for f in "$D"/out/detail-*.jsonl.gz; do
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

# v25 修正點①：usage 目錄可能還不存在，git add 到不存在 pathspec 會整批失敗
#   （實測：add drop status usage 全項不進 staging →「無新檔」→兩天上行全斷的另一半）
git add drop status 2>/dev/null || git add drop 2>/dev/null || true
[ -e usage ] && git add usage
# v25：髒檔先落地成 commit，再 rebase（髒樹 rebase 會靜默失敗＝這兩天上行全斷的根因）；
# 無新檔但本地有未推提交（前輪 push 失敗留下）時照樣補送，不然舊交件永遠卡住。
HAVE_NEW=0
if ! git diff --cached --quiet; then
  git -c user.name=phone-a -c user.email=phone-a@local commit -q -m "drop $(date -u +%Y%m%dT%H%M%SZ)" && HAVE_NEW=1
fi
AHEAD=$(git rev-list --count origin/main..HEAD 2>/dev/null || echo 1)
if [ "$HAVE_NEW" = 0 ] && [ "$AHEAD" = 0 ]; then echo "[push] 無新檔"; exit 0; fi
[ "$HAVE_NEW" = 0 ] && echo "[push] 無新檔，補送本地 $AHEAD 筆未推提交"
# v25 修正點③（實測教訓）：rebase 重放 commit 需要 committer 身分，沒有就 abort
#   回滾本地 commit，而 origin/main 已前移 → push 見 "Everything up-to-date"
#   假報成功、交件悄悄消失。一律 -c 帶身分（-c 會傳給 rebase 子行程）。
GG="-c user.name=phone-a -c user.email=phone-a@local"
if ! GGIT $GG pull --rebase origin main >/dev/null 2>&1; then
  echo "[push] ⚠ rebase 失敗，暫存髒檔重試（⛔自己人擋的，非 GitHub 回應）"
  git stash push -u -q -m push-retry || true
  if ! GGIT $GG pull --rebase origin main >/dev/null 2>&1; then
    echo "[push] ⛔ rebase 再失敗，保留本地提交不強推（下輪自動重試）"
    git stash pop -q || true
    exit 1
  fi
  git stash pop -q || echo "[push] ⚠ stash pop 未套用（不影響已 commit 的交件檔）"
fi
GGIT push origin HEAD:main 2>/dev/null || true
# 驗收＝remote-tracking 真的收到我們的 HEAD（"Everything up-to-date" 不算）
git fetch -q origin main 2>/dev/null || true
if [ "$(git rev-parse HEAD)" = "$(git rev-parse origin/main 2>/dev/null)" ]; then
  echo "[push] 上行完成"
else
  echo "[push] ⛔ push 未送達（本地提交保留，下輪自動重試）"
  exit 1
fi
