#!/usr/bin/env bash
# hermes_home_sync.sh — 把 ~/.hermes 狀態同步進 hermes-agent-20261018 repo 並推送
set -euo pipefail
export PATH="$HOME/.local/bin:$PATH"
REPO="$HOME/hermes-agent-20261018"
S="$REPO/agent-state"
R="rsync -a --delete --exclude=.hub --exclude=.usage* --exclude=.locks --exclude=*.tmp --exclude=.curator_ledger*"

cd "$REPO" || exit 1

# default profile
$R ~/.hermes/skills/  "$S/default/skills/"
$R ~/.hermes/scripts/ "$S/default/scripts/"
$R ~/.hermes/memories/ "$S/default/memories/"
mkdir -p "$S/default/cron" && cp ~/.hermes/cron/jobs.json "$S/default/cron/"
cp ~/.hermes/config.yaml ~/.hermes/profile.yaml ~/.hermes/channel_directory.json "$S/config/" 2>/dev/null || true

# profiles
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

# 狀態檔（只收 <1MB 的狀態檔；報告 md 與大池不收）
mkdir -p "$S/data"
find ~/.hermes/data -maxdepth 1 -type f -size -1000000c ! -name ".*" ! -name "*.bak-*" ! -name "*.log" \
  ! -name "*.md" -exec cp {} "$S/data/" \;

# systemd units
mkdir -p "$S/systemd" && cp -r ~/.config/systemd/user/hermes-* "$S/systemd/" 2>/dev/null || true

# 本機補丁與安裝 commit
git -C ~/.hermes/hermes-agent rev-parse HEAD > "$S/patches/installed_commit.txt"
git -C ~/.hermes/hermes-agent diff > "$S/patches/local-patches.patch"

# env 變數名稱清單（只名稱，不帶值）
{ grep -oP '^[A-Z][A-Z0-9_]+(?==)' ~/.hermes/.env 2>/dev/null || true
  for f in "$HOME"/.hermes/profiles/*/.env; do
    [ -f "$f" ] && grep -oP '^[A-Z][A-Z0-9_]+(?==)' "$f" | sed "s|^|$(basename "$(dirname "$f")"):|"
  done; } | sort -u > "$S/config/env-var-names.txt"

# 密鑰守門：發現疑似真密鑰就中止不推
HITS=$(grep -rIlE 'gh[oupsr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{36}|sk-[A-Za-z0-9]{32,}|AIza[0-9A-Za-z_-]{35}|xox[baprs]-[A-Za-z0-9-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY' "$S" \
  | grep -v 'github/scripts/git-credential-token.py' | grep -v 'hermes-agent/references/native-mcp.md' || true)
if [ -n "$HITS" ]; then
  echo "SECRET_SCAN_FAIL:"; echo "$HITS"; exit 2
fi

git add -A
if git diff --cached --quiet; then
  echo "NO_CHANGE"
else
  git commit -m "agent-state: sync $(date '+%Y-%m-%d %H:%M')" -q
  git push -q origin main
  echo "PUSHED $(git rev-parse --short HEAD)"
fi
