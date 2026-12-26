#!/usr/bin/env bash
# git_drop.sh — 591relay-drop repo 的本機 git 門面（token 只從密鑰檔取，不入 URL/config）
# 用法：git_drop.sh <clone|pull|push> [訊息]
set -euo pipefail
TKFILE="$HOME/.hermes/secrets/591_git_drop_token"
REPO="https://github.com/edwei-2021/591relay-drop.git"
D="$HOME/Task1222A/drop-repo"
CRE=(-c credential.helper=
  -c "credential.helper=!f(){ echo username=oauth2; echo password=\$(cat '$TKFILE'); };f")
case "${1:-}" in
  clone)
    [ -d "$D/.git" ] || git "${CRE[@]}" clone -q "$REPO" "$D"
    ;;
  pull)
    cd "$D" && git "${CRE[@]}" pull --rebase -q origin main
    ;;
  push)
    cd "$D" && git add drop status cmd && git -c user.name=H -c user.email=h@local \
      commit -q -m "${2:-update}" && git "${CRE[@]}" push -q origin HEAD:main
    ;;
  *) echo "用法: git_drop.sh <clone|pull|push> [commit訊息]"; exit 2 ;;
esac
