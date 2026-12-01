#!/usr/bin/env bash
# hermes_home_sync.sh — ~/.hermes 與各任務目錄 → hermes-agent-20261018 repo
# Ed 12-01 指令：所有更新走 PR（不直推 main），保留可 rollback 的脈絡與設定備份
set -euo pipefail
export PATH="$HOME/.local/bin:$PATH"
REPO="$HOME/hermes-agent-20261018"
S="$REPO/agent-state"
BRANCH=agent-state-sync
R="rsync -a --delete --exclude=.hub --exclude=.usage* --exclude=.locks --exclude=*.tmp --exclude=.curator_ledger*"
RT="rsync -a --delete --delete-excluded --max-size=500k --exclude=*.jsonl --exclude=*.db --exclude=*.pkl --exclude=*.zip --exclude=*.xlsx --exclude=*.log --exclude=*.png --exclude=*.jpg --exclude=*.tmp --exclude=*.bak* --exclude=*.html --exclude=**/_* --exclude=__pycache__ --exclude=node_modules --exclude=.venv --exclude=.git"

cd "$REPO" || exit 1
git fetch -q origin main
git checkout -q -B main origin/main

# --- 收集 ---
$R ~/.hermes/skills/  "$S/default/skills/"
$R ~/.hermes/scripts/ "$S/default/scripts/"
$R ~/.hermes/memories/ "$S/default/memories/"
mkdir -p "$S/default/cron" && cp ~/.hermes/cron/jobs.json "$S/default/cron/"
cp ~/.hermes/config.yaml ~/.hermes/profile.yaml ~/.hermes/channel_directory.json "$S/config/" 2>/dev/null || true

for p in "$HOME"/.hermes/profiles/*/; do
  name=$(basename "$p")
  mkdir -p "$S/profiles/$name"
  for f in SOUL.md profile.yaml config.yaml watchlist.json; do
    [ -f "$p$f" ] && cp "$p$f" "$S/profiles/$name/"
  done
  for d in skills memories scripts plugins hooks skins; do
    [ -d "$p$d" ] && mkdir -p "$S/profiles/$name/$d" && $R "$p$d/" "$S/profiles/$name/$d/"
  done
  [ -f "$p/cron/jobs.json" ] && mkdir -p "$S/profiles/$name/cron" && cp "$p/cron/jobs.json" "$S/profiles/$name/cron/"
done

mkdir -p "$S/data"
find ~/.hermes/data -maxdepth 1 -type f -size -1000000c ! -name ".*" ! -name "*.bak-*" ! -name "*.log" \
  ! -name "*.md" -exec cp {} "$S/data/" \;

mkdir -p "$S/systemd" && cp -r ~/.config/systemd/user/hermes-* "$S/systemd/" 2>/dev/null || true
git -C ~/.hermes/hermes-agent rev-parse HEAD > "$S/patches/installed_commit.txt"
git -C ~/.hermes/hermes-agent diff > "$S/patches/local-patches.patch"

{ grep -oP '^[A-Z][A-Z0-9_]+(?==)' ~/.hermes/.env 2>/dev/null || true
  for f in "$HOME"/.hermes/profiles/*/.env; do
    [ -f "$f" ] && grep -oP '^[A-Z][A-Z0-9_]+(?==)' "$f" | sed "s|^|$(basename "$(dirname "$f")"):|"
  done; } | sort -u > "$S/config/env-var-names.txt"

# 各任務目錄（腳本、設定、報告產出；排除大資料快取與 >500k 單檔）
for t in "$HOME"/Task* "$HOME"/HousePurchase "$HOME"/purchase "$HOME"/CommonTasks "$HOME"/共同任務A "$HOME"/tw-writing; do
  [ -d "$t" ] || continue
  n=$(basename "$t")
  case "$n" in *.tar.gz|*backup*) continue ;; esac
  mkdir -p "$S/tasks/$n" && $RT "$t/" "$S/tasks/$n/"
done

# --- 密鑰守門（含 TG bot token / FB token / JWT 型樣式）---
HITS=$(grep -rIlE 'gh[oupsr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{36}|sk-[A-Za-z0-9]{32,}|AIza[0-9A-Za-z_-]{35}|xox[baprs]-[A-Za-z0-9-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY|[0-9]{9,10}:[A-Za-z0-9_-]{30,}|EAA[A-Za-z0-9_-]{50,}|eyJ[A-Za-z0-9_-]{30,}\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}' "$S" \
  | grep -v 'github/scripts/git-credential-token.py' | grep -v 'hermes-agent/references/native-mcp.md' || true)
if [ -n "$HITS" ]; then
  echo "密鑰掃描中止本次同步："; echo "$HITS" | head -5; exit 2
fi

# --- PR 流程（Ed 指令：不直推 main）---
git add -A
if git diff --cached --quiet; then
  : # 無變化不通知
else
  SUMMARY=$( (git diff --cached --stat | tail -1) 2>/dev/null | sed 's/^ *//' || true)
  FILES=$( (git diff --cached --name-status | head -40) || true)
  git checkout -q -B "$BRANCH"
  git commit -q -m "agent-state: sync $(date '+%Y-%m-%d %H:%M')"
  git push -q -f origin "$BRANCH"
  PR_URL=$(gh pr list --repo edwei-2021/hermes-agent-20261018 --head "$BRANCH" --state open --json url --jq '.[0].url' || true)
  if [ -z "$PR_URL" ]; then
    { echo "H 自動狀態同步 $(date '+%Y-%m-%d %H:%M')"
      echo ""
      echo "變更：$SUMMARY"
      echo ""
      echo '```'; echo "$FILES"; echo '```'
      echo ""
      echo "rollback：revert 本次 merge commit，或 checkout main 上任一歷史快照。"
      echo "合併前 main 保持舊快照；本 PR head 每次同步 force-update 到最新狀態。"
    } > /tmp/pr_body.md
    PR_URL=$(gh pr create --repo edwei-2021/hermes-agent-20261018 --base main --head "$BRANCH" \
      --title "agent-state sync $(date '+%Y-%m-%d')" --body-file /tmp/pr_body.md)
    echo "H 狀態備份 PR 開出：$PR_URL（$SUMMARY）"
  else
    echo "H 狀態備份 PR 更新：$PR_URL（$SUMMARY）"
  fi
fi
