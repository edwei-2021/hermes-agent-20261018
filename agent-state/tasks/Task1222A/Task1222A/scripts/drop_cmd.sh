#!/usr/bin/env bash
# drop_cmd.sh — 下欄控制：寫 cmd/cmd.txt 進 591relay-drop（手機每 30 分取信；02:30 開工）
# 用法：drop_cmd.sh <鍵=值…>（鍵值正典見 ~/Task1222A/CMD-CONTRACT.md，v10）
#   例：drop_cmd.sh mode=probe city=tn
#       drop_cmd.sh mode=scan city=tn regionid=7 cityname=台南市 sections=12:東區,13:北區 firstd=12,13
set -euo pipefail
D="$HOME/Task1222A/drop-repo"
G="$HOME/Task1222A/scripts/git_drop.sh"
[ $# -ge 1 ] || { echo "用法: drop_cmd.sh mode=run|pause [target=NNN]"; exit 2; }
"$G" pull
# v2 起合併語意（教訓 12-26：整檔覆寫曾把 city=tn 蓋掉，手機退回預設台北）：
# 既有鍵保留、給的新鍵覆寫、del=K1,K2 刪鍵。
declare -A KV=()
while IFS='=' read -r k v; do [ -n "$k" ] && KV["$k"]="$v"; done < "$D/cmd/cmd.txt" 2>/dev/null || true
for kv in "$@"; do
  k="${kv%%=*}"
  if [ "$k" = "del" ]; then
    IFS=',' read -ra ds <<< "${kv#del=}"
    for d in "${ds[@]}"; do unset "KV[$d]" || true; done
  else
    KV["$k"]="${kv#*=}"
  fi
done
: > "$D/cmd/cmd.txt"
for k in "${!KV[@]}"; do echo "$k=${KV[$k]}"; done | sort > "$D/cmd/cmd.txt"
"$G" push "cmd: $(tr '\n' ' ' < "$D/cmd/cmd.txt" | tr -d ' ')"
echo "已下指令（合併後全文）："; cat "$D/cmd/cmd.txt"
