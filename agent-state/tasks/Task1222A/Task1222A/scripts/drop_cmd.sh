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
{
  for kv in "$@"; do echo "$kv"; done
} > "$D/cmd/cmd.txt"
"$G" push "cmd: $(tr '\n' ' ' < "$D/cmd/cmd.txt" | tr -d ' ')"
echo "已下指令：$(tr '\n' ' ' < "$D/cmd/cmd.txt")（手機下一輪生效）"
