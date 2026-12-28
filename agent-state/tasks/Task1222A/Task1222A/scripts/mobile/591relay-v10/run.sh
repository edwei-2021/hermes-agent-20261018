#!/data/data/com.termux/files/usr/bin/bash
# 每日執行入口：狀態與輸出都留在解壓縮目錄內；掃描→TG 交件→git 上行
# v10：cmd 增加城市契約鍵（city/regionid/cityname/sections/firstd/sectionprobe/reset）
set -uo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
export PHONE591_STATE="$D/state" PHONE591_OUT="$D/out"
mkdir -p "$D/state" "$D/out"

# 控制欄（H 透過 repo cmd/cmd.txt 下指令；檔不存在＝預設 run）
MODE=run; TARGET=""
CMD="$HOME/.phone591/drop/cmd/cmd.txt"
if [ -f "$HOME/.phone591/git_token" ] && [ -d "$HOME/.phone591/drop/.git" ]; then
  (cd "$HOME/.phone591/drop" && git -c credential.helper= \
     -c "credential.helper=!f(){ echo username=oauth2; echo password=\$(cat '$HOME/.phone591/git_token'); };f" \
     pull --rebase -q origin main >/dev/null 2>&1) || true   # 先取信再讀指令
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
fi
[ -n "$CITY" ] && export PHONE591_CITY="$CITY"   # cmd 為正典：city 顯式值永遠生效
[ -z "${PHONE591_TARGET:-}" ] && [ -n "$TARGET" ] && export PHONE591_TARGET="$TARGET"

# 呼叫者：sched＝排程（受 cmd pause 管）；手動跑＝Ed 明示意志，不受 pause 擋
# probe＝repo 下達的明示指令（換城市必經探測），pause 不擋
CALLER="${1:-run}"
if [ "$MODE" = "probe" ]; then
  python3 "$D/phone_591_sale.py" probe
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
