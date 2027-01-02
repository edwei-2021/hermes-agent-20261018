#!/data/data/com.termux/files/usr/bin/bash
# 591 relay 一鍵安裝（通用版）——從 Telegram 下載目錄直接裝，免自己解壓。
# 用法（Termux 內，zip 從 TG 下載後）：
#   bash ~/storage/shared/Download/Telegram/setup.sh
#   （或指定 zip：bash setup.sh /路徑/591relay-v13.zip）
# 可重複執行；帳本在 ~/.phone591（安裝目錄外），重裝歸零不了當日用量。
set -u
# 正典 sha 表（H 交付時更新；格式 vNN:sha前12碼）
SHAS="v14:5ed0407d7f3d v15:4b9a22390416 v16:be153bee771c v17:ceaf335df1e1 v18:3c9bd4faa57e v19:1281e35b4400 v20:fd7413d87acc v21:d829e57e4c4a v22:e34f30d20ee4 v23:82a3791918b9 v24:1f902b9615c0 v25:948a03c3c947 v26:94987d4e74e9 v27:18af2faea3dc v28:ff8765c48f5e v29:9f5561e70290 v30:165c3cd77c05"
say(){ printf '\n\033[1m▶ %s\033[0m\n' "$1"; }
warn(){ printf '\n\033[33m⚠ %s\033[0m\n' "$1"; }
die(){ printf '\n\033[31m✗ %s\033[0m\n' "$1"; exit 1; }

# 0) Termux 檢查（--mock 供 H 本機測流程）
if [ "${1:-}" != "--mock" ]; then
  case "${PREFIX:-}" in
    *com.termux*) ;;
    *) die "請在 Termux(F-Droid 版) 裡執行本腳本";;
  esac
else
  shift; warn "mock 模式：僅測試用"
fi

# 1) 找 zip：參數 > TG 下載目錄最新 591relay-v*.zip > 常見下載處
find_zip(){
  [ $# -gt 0 ] && { [ -f "$1" ] && { echo "$1"; return 0; }; die "指定的 zip 不存在：$1"; }
  local d f best="" bt=0
  for d in "$HOME/storage/shared/Download/Telegram" \
           "$HOME/storage/shared/Download" \
           "$HOME/downloads" "$HOME/Download" "$HOME"; do
    [ -d "$d" ] || continue
    for f in "$d"/591relay-v*.zip; do
      [ -f "$f" ] || continue
      local t; t=$(stat -c %Y "$f" 2>/dev/null || echo 0)
      [ "$t" -gt "$bt" ] && { best="$f"; bt=$t; }
    done
  done
  [ -n "$best" ] && { echo "$best"; return 0; }
  die "找不到 591relay-v*.zip——先在 Telegram 群裡把最新版 zip 存檔（下載完成），再重跑本腳本"
}
ZIP="$(find_zip "$@")"
say "使用安裝檔：$ZIP"

# 2) 驗 zip 內容與版本
command -v unzip >/dev/null || { say "安裝 unzip"; pkg install -y unzip || die "unzip 裝不起來——檢查網路"; }
# 相容兩種打包：裸檔名 或 591relay/ 前綴（v24 起 H 慣用前綴版）
unzip -l "$ZIP" "*/phone_591_sale.py" "*/run.sh" "*/install.sh" >/dev/null 2>&1 \
  || unzip -l "$ZIP" phone_591_sale.py run.sh install.sh >/dev/null 2>&1 \
  || die "zip 內容不完整（缺 phone_591_sale.py/run.sh/install.sh）——檔可能沒下載完，重下載後再跑"
SHA256=$(sha256sum "$ZIP" | cut -c1-12)
VER=$(basename "$ZIP" .zip); VER=${VER#591relay-}
CANON=""; for kv in $SHAS; do [ "${kv%%:*}" = "$VER" ] && CANON="${kv#*:}"; done
if [ -n "$CANON" ] && [ "$SHA256" = "$CANON" ]; then
  echo "完整性 OK：$VER sha $SHA256＝正典"
elif [ -z "$CANON" ]; then
  warn "$VER 不在正典表（H 可能改交新版但沒更新本腳本），繼續安裝（5 秒內 Ctrl+C 可停）"; sleep 5
else
  warn "sha $SHA256 ≠ $VER 正典 $CANON——不是交付的原始檔，繼續安裝（5 秒內 Ctrl+C 可停）"; sleep 5
fi

# 3) 安裝目錄：舊安裝在場→原地升級；否則裝到 zip 旁邊的 591relay/
INSTALL_DIR=""
OLD="$HOME/storage/shared/Download/Telegram/591relay"
if [ -d "$OLD" ] && [ -f "$OLD/run.sh" ]; then
  INSTALL_DIR="$OLD"
else
  INSTALL_DIR="$(dirname "$ZIP")/591relay"
fi

# 4) 舊檔改名保留（不 rm；帳本本就在 ~/.phone591，此舉純保險）
if [ -d "$INSTALL_DIR" ] && [ -f "$INSTALL_DIR/run.sh" ]; then
  BAK="${INSTALL_DIR%/}.bak-$(date +%Y%m%d%H%M%S)"
  say "保留舊版 → $BAK"
  mv "$INSTALL_DIR" "$BAK" || die "搬移舊目錄失敗——手動把 $INSTALL_DIR 改名後重跑"
fi

# 5) 解壓並進場安裝（install.sh：依賴/排程/token——既有 token 自動沿用）
say "解壓到 $INSTALL_DIR"
mkdir -p "$INSTALL_DIR" || die "無法建立 $INSTALL_DIR"
( cd "$INSTALL_DIR" && unzip -oq "$ZIP" ) || die "解壓失敗"
# 前綴版 zip：解出多一層 591relay/ → 內容上移一层（兩種打包都收斂到 $INSTALL_DIR 直下）
if [ ! -f "$INSTALL_DIR/install.sh" ] && [ -f "$INSTALL_DIR/591relay/install.sh" ]; then
  mv "$INSTALL_DIR/591relay/"* "$INSTALL_DIR/" 2>/dev/null
  mv "$INSTALL_DIR/591relay/".?* "$INSTALL_DIR/" 2>/dev/null
  rmdir "$INSTALL_DIR/591relay" 2>/dev/null
fi
[ -f "$INSTALL_DIR/install.sh" ] || die "解壓後找不到 install.sh"
say "執行 install.sh"
( cd "$INSTALL_DIR" && bash install.sh ) || die "install.sh 未完成——照上面訊息處理後，進 $INSTALL_DIR 重跑 bash install.sh"

# 6) 收尾驗證＋下一步
( cd "$INSTALL_DIR" && python3 -c "import ast;ast.parse(open('phone_591_sale.py').read())" ) \
  || die "phone_591_sale.py 破損——重發 zip 再跑"
say "安裝完成（$VER）。接著："
echo "  1) 關 WiFi、開【行動數據】（必須！家用 IP 正被 591 標記）"
echo "  2) cd ~/storage/shared/Download/Telegram/591relay && bash run.sh"
echo "     ← 一定用上面這條絕對路徑（舊終端的目前目錄可能黏在備份舊檔）"
echo "  3) 之後每日自動排程照跑；開新終端會看到狀態橫幅"
