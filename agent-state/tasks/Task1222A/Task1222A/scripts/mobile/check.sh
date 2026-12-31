#!/data/data/com.termux/files/usr/bin/bash
# check.sh — git 通道體檢（唯讀，不修任何東西）。用法：bash check.sh
D="$(cd "$(dirname "$0")" && pwd)"
TK="$HOME/.phone591/git_token"
R="https://github.com/edwei-2021/591relay-drop.git"
echo "== token =="
if [ ! -f "$TK" ]; then
  echo "✗ 沒有 token 檔 → 先跑 bash install.sh"
  exit 1
fi
N=$(wc -c < "$TK"); echo "token 檔存在：$N 字元（正常 93；不對＝重貼）"
source "$D/git_common.sh"
echo "== 通道測試（v24 header 法） =="
if GGIT ls-remote "$R" HEAD >/dev/null 2>&1; then
  echo "✓ header 法：通過——token 活、通道通"
  [ "$N" -eq 93 ] || echo "⚠ 但 token 長度異常，建議重貼"
else
  echo "✗ header 法：失敗——GitHub 拒絕這支 token"
  echo "  → 重做一支 fine-grained token（Contents: Read and write，到期選長），重跑 install.sh"
fi
