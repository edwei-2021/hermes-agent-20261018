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
MODE=run; TARGET=""
CMD="$HOME/.phone591/drop/cmd/cmd.txt"
# v17：指令改走 HTTPS 直取（api.github.com，本機與手機都實測得到；8 秒逾時、失敗會吭聲）
if [ -f "$HOME/.phone591/git_token" ]; then
  python3 - "$HOME/.phone591/git_token" "$CMD" <<'PY' || echo "[cmd] ⚠ 直取失敗，本輪沿用舊指令"
import base64, os, sys, urllib.request
tk, dst = sys.argv[1], sys.argv[2]
auth = base64.b64encode(("oauth2:" + tk.strip()).encode()).decode()
req = urllib.request.Request(
    "https://api.github.com/repos/edwei-2021/591relay-drop/contents/cmd/cmd.txt",
    headers={"Authorization": "***" + auth,
             "Accept": "application/vnd.github.raw",
             "User-Agent": "591relay"})
body = urllib.request.urlopen(req, timeout=8).read()
os.makedirs(os.path.dirname(dst), exist_ok=True)
with open(dst + ".new", "wb") as f:
    f.write(body)
os.replace(dst + ".new", dst)
print("[cmd] HTTPS 取回最新指令")
PY
fi
if [ -d "$HOME/.phone591/drop/.git" ] && [ -f "$HOME/.phone591/git_token" ]; then
  (cd "$HOME/.phone591/drop" && git -c credential.helper= \
     -c "credential.helper=!f(){ echo username=oauth2; echo password=\$(cat '$HOME/.phone591/git_token') };f" \
     fetch -q origin main >/dev/null 2>&1 \
     && git checkout -q FETCH_HEAD -- cmd 2>/dev/null) || true
     # 保險：HTTPS 直取失敗時仍試 git（髒工作區不擋）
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
  export PHONE591_HTMLURL="$(grep -E '^htmlurl=' "$CMD" | tail -1 | cut -d= -f2 || true)"
fi
[ -n "$CITY" ] && export PHONE591_CITY="$CITY"   # cmd 為正典：city 顯式值永遠生效
[ -z "${PHONE591_TARGET:-}" ] && [ -n "$TARGET" ] && export PHONE591_TARGET="$TARGET"

# 呼叫者：sched＝排程（受 cmd pause 管）；手動跑＝Ed 明示意志，不受 pause 擋
# probe＝repo 下達的明示指令（換城市必經探測），pause 不擋
CALLER="${1:-run}"
if [ "$MODE" = "probe" ]; then
  export PHONE591_MODE_TAG=probe
  python3 "$D/phone_591_sale.py" probe
elif [ "$MODE" = "htmlprobe" ]; then
  export PHONE591_MODE_TAG=probe
  python3 "$D/phone_591_sale.py" htmlprobe
elif [ "$CALLER" = "sched" ] && [ "$MODE" = "pause" ]; then
  echo "[run] cmd=pause，本輪不動 591（僅上行狀態）"
elif [ "$CALLER" = "deliver" ]; then
  python3 "$D/phone_591_sale.py" deliver
else
  python3 "$D/phone_591_sale.py" run
fi

# git 上行（未裝＝靜默略過，舊部署不受影響）
if [ -f "$HOME/.phone591/git_token" ] && [ -d "$HOME/.phone591/drop/.git" ]; then
  bash "$D/push_drop.sh" || echo "[run] 上行失敗（狀態保留，下輪重試）"
fi
