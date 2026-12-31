#!/data/data/com.termux/files/usr/bin/bash
# 591 手機中繼 一鍵安裝——在解壓縮目錄中執行：bash install.sh
set -u
export GIT_TERMINAL_PROMPT=0   # v16：git 嚴禁互動要帳號密碼（一律走 token）
D="$(cd "$(dirname "$0")" && pwd)"
say(){ printf '\n\033[1m▶ %s\033[0m\n' "$1"; }
die(){ printf '\n\033[31m✗ %s\033[0m\n' "$1"; exit 1; }

# 1) 環境檢查
case "${PREFIX:-}" in
  *com.termux*) ;;
  *) die "請在 Termux(F-Droid 版) 裡執行本腳本，且先解壓縮整個 591relay 資料夾";;
esac
command -v apt-get >/dev/null || die "找不到 Termux 套件管理(apt)，請更新 Termux 後重試"
echo "環境 OK：Termux／$(uname -m)／Android $(getprop ro.build.version.release 2>/dev/null || echo '?')"

# 2) 儲存空間權限（要讀 Download）
if [ ! -d "$HOME/storage/shared" ]; then
  say "第一次需要儲存空間權限：彈窗請按【允許】"
  termux-setup-storage || die "儲存權限設定失敗"
fi

# 3) 裝依賴
need=()
command -v python3 >/dev/null || need+=(python)
command -v git >/dev/null || need+=(git)
if [ "${#need[@]}" -gt 0 ]; then
  say "安裝依賴：${need[*]}（要網路，幾分鐘）"
  pkg update -y || true
  # shellcheck disable=SC2086
  pkg install -y "${need[@]}" || die "套件安裝失敗——檢查網路後重跑 bash install.sh"
else
  echo "依賴已齊：python／git"
fi

# 4) 每日排程：不用 runit/cron（實機屢報 service directory 錯），改常駐排程
say "啟動每日 02:30 常駐排程"
mkdir -p "$D/out"
# v17：先殺舊常駐/舊掃描進程（舊檔目錄被安裝搬走後，舊程式會拿舊碼劫持排程）
pkill -f "scheduler.py" 2>/dev/null && { echo "已停掉舊常駐排程"; sleep 1; }
pkill -f "phone_591_sale.py" 2>/dev/null && sleep 1
nohup python3 "$D/scheduler.py" >> "$D/out/sched.log" 2>&1 &
sleep 1
pgrep -f "scheduler.py" >/dev/null 2>&1 || die "排程常駐啟動失敗——截圖給 H"
# 開機自啟鉤子（Termux 載入時執行）
mkdir -p "$HOME/.termux/boot"
printf '#!/data/data/com.termux/files/usr/bin/bash\npgrep -f scheduler.py >/dev/null 2>&1 || nohup python3 %s/scheduler.py >> %s/out/sched.log 2>&1 &\n' "$D" "$D" > "$HOME/.termux/boot/591relay"
chmod 700 "$HOME/.termux/boot/591relay"
# 清掉舊版殘留的 crontab 行（若有）
crontab -l 2>/dev/null | grep -v '591relay-run' | crontab - 2>/dev/null || true
termux-wake-lock 2>/dev/null || echo "（喚鎖指令不可用：請手動把 Termux 加入省電白名單）"

# 5) bot token（存 Termux 私人目錄，不放 SD 卡）
TK="$HOME/.phone591/bot_token"
mkdir -p "$HOME/.phone591" && chmod 700 "$HOME/.phone591"
if [ -f "$D/token.txt" ]; then
  tr -d ' \t\r\n' < "$D/token.txt" > "$TK" && rm -f "$D/token.txt"
  say "已從 token.txt 讀入 token"
elif [ ! -s "$TK" ]; then
  say "向 BotFather 要 @h4ed_bot 的 token（傳 /token），貼在下面（螢幕不會顯示）"
  read -rsp "token> " T; echo
  [ "${#T}" -ge 30 ] || die "token 太短，沒寫入；重跑 bash install.sh"
  printf '%s' "$T" > "$TK"; unset T
else
  say "偵測到既有 token，沿用"
fi
chmod 600 "$TK"

# 5.5) git 上下行通道（591relay-drop repo；v23：憑證統一 store --file 一個檔）
say "設定 git 上下行通道"
GT="$HOME/.phone591/git_token"
if [ ! -s "$GT" ]; then
  say "貼上 GitHub fine-grained token（只能寫 591relay-drop 那組，github_pat_ 開頭；螢幕不顯示）"
  read -rsp "git token> " G; echo
  [ "${#G}" -ge 40 ] || die "git token 太短，沒寫入；重跑 bash install.sh"
  printf '%s' "$G" > "$GT"; unset G
else
  echo "沿用既有 git token"
fi
chmod 600 "$GT"
DROPD="$HOME/.phone591/drop"
# v24：憑證檔作廢——v23 的 printf 範本遭遮罩層改寫成壞憑證（12-29 病根）；統一走 git_common.sh
source "$D/git_common.sh"
if [ ! -d "$DROPD/.git" ]; then
  GGIT -c init.defaultBranch=main \
    clone -q https://github.com/edwei-2021/591relay-drop.git "$DROPD" \
    || die "drop repo clone 失敗——token 或網路問題；重跑 bash install.sh"
else
  git -C "$DROPD" remote set-url origin https://github.com/edwei-2021/591relay-drop.git
fi
# 即時驗證：收發各通一次（收＝fetch，發＝ls-remote；失敗当场講，不留到跑整輪才發現）
GGIT -C "$DROPD" fetch -q origin main \
  && echo "收件通道 OK（git fetch 通）" \
  || { bash "$D/check.sh"; die "git fetch 失敗——體檢見上（截圖給 H）"; }
GGIT -C "$DROPD" push --dry-run -q origin HEAD:refs/dryrun >/dev/null 2>&1 \
  && echo "上行通道 OK（push 權限通）" \
  || echo "⚠ push 權限檢查失敗（token 可能唯讀）——交件會上不去，截圖給 H"

# 6) 自體檢查
mkdir -p "$HOME/.phone591/state" "$D/out"
python3 - "$D/phone_591_sale.py" <<'PY' || die "phone_591_sale.py 破損"
import ast,sys; ast.parse(open(sys.argv[1]).read())
PY

# 7) 終端狀態橫幅（v11：開新終端即顯示任務範圍＋今日用量）
BRC="$HOME/.bashrc"
if ! grep -q "591-STATUS-banner" "$BRC" 2>/dev/null; then
  { printf '\n# 591-STATUS-banner —— 開終端顯示 591 relay 狀態\n'
    printf '[ -f "%s/STATUS.txt" ] && { echo ""; echo "── 591 relay ────────────"; cat "%s/STATUS.txt"; }\n' "$D" "$D"; } >> "$BRC"
  echo "已加入 bashrc 橫幅（下一次開終端開始顯示）"
fi

# 8) v26：裝完立即補送前輪「已打包未推」的交件檔——上行修好的第一時間回血，
#    Ed 不必再手動跑 push_drop.sh（push_drop 自帶防呆：無 token/未 clone 即略過）
if [ -d "$HOME/.phone591/drop/.git" ]; then
  echo "── 立即補送未推的交件檔 ──"
  bash "$D/push_drop.sh" || echo "⚠ 補送未成功（下輪排程自動重試）"
fi

say "安裝完成。接著："
echo "  1) 關 WiFi、開【行動數據】（必須！家用 IP 正被 591 標記）"
echo "  2) 冒煙測試 2 頁：  PHONE591_TARGET=2 bash run.sh"
echo "     群裡看到 .jsonl.gz ＋ terminal 出現「[push] 上行完成」＝雙通道都通"
echo "  3) 之後每日 02:30 自動跑；手動補跑：bash run.sh"
echo "  4) 把省電模式對 Termux 設為【無限制】（設定→開發人員/電池→允許背景執行）"
