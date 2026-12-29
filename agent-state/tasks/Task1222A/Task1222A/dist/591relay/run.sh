#!/data/data/com.termux/files/usr/bin/bash
# 每日執行入口：輸出在解壓縮目錄內；掃描→TG 交件→git 上行
# v10：cmd 增加城市契約鍵（city/regionid/cityname/sections/firstd/sectionprobe/reset）
# v11：state/帳本搬到安裝目錄外（~/.phone591/state）——重裝不洗日額；帳本隨上行進 repo
set -uo pipefail
export GIT_TERMINAL_PROMPT=0   # v16：git 嚴禁互動要帳號密碼（一律走 token）
D="$(cd "$(dirname "$0")" && pwd)"
case "$D" in
  *.bak-*) echo "[run] ⚠ 這在舊版備份目錄（$D）——先 cd ~/storage/shared/Download/Telegram/591relay 再跑"; exit 1;;
esac
export PHONE591_STATE="$HOME/.phone591/state" PHONE591_OUT="$D/out"
mkdir -p "$PHONE591_STATE" "$D/out"
# 遷移 v10 舊 state（在安裝目錄內）：同日頁數取大、熔斷取晚、帳本併入後清舊址
if [ -f "$D/state/state.json" ]; then
  python3 - "$D/state" "$PHONE591_STATE" <<'PY' || echo "[run] state 遷移失敗（不阻擋）"
import json, os, sys
old, new = sys.argv[1], sys.argv[2]
def load(p):
    try: return json.load(open(p))
    except Exception: return {}
o, n = load(os.path.join(old, "state.json")), load(os.path.join(new, "state.json"))
if o.get("date") == n.get("date"):
    o["pages"] = max(int(o.get("pages", 0) or 0), int(n.get("pages", 0) or 0))
    o["breaker_until"] = max(int(o.get("breaker_until", 0) or 0),
                             int(n.get("breaker_until", 0) or 0))
m = o if int(o.get("pages", 0) or 0) >= int(n.get("pages", 0) or 0) else n
json.dump(m, open(os.path.join(new, "state.json"), "w"))
have, upath = set(), os.path.join(new, "usage.jsonl")
if os.path.exists(upath):
    have = set(upath.read_text().split("\n"))
op = os.path.join(old, "usage.jsonl")
if os.path.exists(op):
    with open(upath, "a") as fh:
        for l in open(op):
            l = l.rstrip("\n")
            if l and l not in have:
                fh.write(l + "\n")
print("[run] state 已遷移至", new)
PY
  rm -rf "$D/state"
fi

# 控制欄（H 透過 repo cmd/cmd.txt 下指令；檔不存在＝預設 run）
mkdir -p "$D/out"
exec > >(tee "$D/out/last_run.txt") 2>&1
MODE=run; TARGET=""
CMD="$HOME/.phone591/drop/cmd/cmd.txt"
# ===== 指令通道 v23：纯 git＋store 憑證檔 =====
# 教訓（12-29 雙機實測）：GitHub 對 python 客戶端（urllib/http.client）的 contents
# API 一律回 404（本機與手機、四種標頭組合全 404；同機同時 curl/git 全 200）
# ——python 直取这条路整個作廢，指令通道只走 git 傳輸。
# 教訓（12-29 手機截圖）：fetch 側 inline helper 把 \$ 斷掉，單引號 $HOME 未展開
# →cat 找不到檔→could not read Username；push 側沒斷檔才一直成功。
# →憑證統一 store --file 一個檔，clone／fetch／push 三處共用同一支。
DROPD="$HOME/.phone591/drop"
CRED="$HOME/.phone591/cred"
ST="$HOME/.phone591/state"
mkdir -p "$ST"
if [ -f "$HOME/.phone591/git_token" ] && { [ ! -f "$CRED" ] || [ "$HOME/.phone591/git_token" -nt "$CRED" ]; }; then
  printf 'https://oauth2:***@github.com\n' "$(cat "$HOME/.phone591/git_token")" > "$CRED"
  chmod 600 "$CRED"
fi
CMDSRC="stale"; CMDERR=""
if [ ! -f "$CRED" ]; then
  CMDERR="無憑證檔（重跑 install.sh 貼 token）"
elif [ ! -d "$DROPD/.git" ]; then
  CMDERR="收件匣未 clone（重跑 install.sh）"
elif GERR=$(GIT_TERMINAL_PROMPT=0 git -C "$DROPD" -c credential.helper= \
        -c "credential.helper=store --file=$CRED" fetch -q origin main 2>&1); then
  if git -C "$DROPD" show FETCH_HEAD:cmd/cmd.txt > "$DROPD/cmd/cmd.txt.new" 2>/dev/null; then
    mkdir -p "$DROPD/cmd"
    mv "$DROPD/cmd/cmd.txt.new" "$CMD"
    CMDSRC="git"
  else
    rm -f "$DROPD/cmd/cmd.txt.new"
    CMDERR="repo 尚無 cmd/cmd.txt（H 還沒下過指令）"
  fi
else
  CMDERR=$(printf '%s' "$GERR" | tail -1)
fi
echo "${CMDSRC}${CMDERR:+|$CMDERR}" > "$ST/cmdsrc.txt"
if [ "$CMDSRC" = "stale" ]; then
  echo "[cmd] ⚠ 收指令失敗（${CMDERR:-原因不明}）——本輪沿用上一份指令，不影響執行"
else
  echo "[cmd] ✓ 已收到指令（走 git）"
fi
if [ -f "$CMD" ]; then
  MODE="$(grep -E '^mode=' "$CMD" | tail -1 | cut -d= -f2)"
  TARGET="$(grep -E '^target=' "$CMD" | tail -1 | cut -d= -f2)"
  CITY="$(grep -E '^city=' "$CMD" | tail -1 | cut -d= -f2)"
  export PHONE591_RID="$(grep -E '^regionid=' "$CMD" | tail -1 | cut -d= -f2 || true)"
  export PHONE591_CITYNAME="$(grep -E '^cityname=' "$CMD" | tail -1 | cut -d= -f2 || true)"
  export PHONE591_SECMAP="$(grep -E '^sections=' "$CMD" | tail -1 | cut -d= -f2 || true)"
  export PHONE591_FIRSTD="$(grep -E '^firstd=' "$CMD" | tail -1 | cut -d= -f2 || true)"
  export PHONE591_SECTIONPROBE="$(grep -E '^sectionprobe=' "$CMD" | tail -1 | cut -d= -f2 || true)"
  export PHONE591_RESET="$(grep -E '^reset=' "$CMD" | tail -1 | cut -d= -f2 || true)"
  export PHONE591_RIDSTART="$(grep -E '^ridstart=' "$CMD" | tail -1 | cut -d= -f2 || true)"
  export PHONE591_RIDEND="$(grep -E '^ridend=' "$CMD" | tail -1 | cut -d= -f2 || true)"
export PHONE591_RESET_BREAKER="$(grep -E '^reset_breaker=' "$CMD" | tail -1 | cut -d= -f2 || true)"
  export PHONE591_HTMLURL="$(grep -E '^htmlurl=' "$CMD" | tail -1 | cut -d= -f2 || true)"
fi
[ -n "$CITY" ] && export PHONE591_CITY="$CITY"   # cmd 為正典：city 顯式值永遠生效
[ -z "${PHONE591_TARGET:-}" ] && [ -n "$TARGET" ] && export PHONE591_TARGET="$TARGET"

# 呼叫者：sched＝排程（受 cmd pause 管）；手動跑＝Ed 明示意志，不受 pause 擋
# probe＝repo 下達的明示指令（換城市必經探測），pause 不擋
# v20→v21：整輪輸出 tee 到 out/last_run.txt（已移到腳本最前，[cmd] 行也收錄）
runpy(){ python3 "$D/phone_591_sale.py" "$@"; }
CALLER="${1:-run}"
if [ "$MODE" = "probe" ]; then
  export PHONE591_MODE_TAG=probe
  runpy probe
elif [ "$MODE" = "htmlprobe" ]; then
  export PHONE591_MODE_TAG=probe
  runpy htmlprobe
elif [ "$CALLER" = "sched" ] && [ "$MODE" = "pause" ]; then
  echo "[run] cmd=pause，本輪不動 591（僅上行狀態）"
elif [ "$CALLER" = "deliver" ]; then
  runpy deliver
else
  runpy run
fi

# git 上行（未裝＝靜默略過，舊部署不受影響）
if [ -f "$HOME/.phone591/git_token" ] && [ -d "$HOME/.phone591/drop/.git" ]; then
  bash "$D/push_drop.sh" || echo "[run] 上行失敗（狀態保留，下輪重試）"
fi
