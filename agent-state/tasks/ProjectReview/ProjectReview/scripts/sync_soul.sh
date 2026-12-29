#!/usr/bin/env bash
# sync_soul.sh — 把 reviewer profile 的 SOUL.md 鏡像進 repo 並開 PR（禁直推 main）
set -euo pipefail
REPO_DIR="${REPO_DIR:-$HOME/ProjectReview}"
SRC="$HOME/.hermes/profiles/reviewer/SOUL.md"
BR="sync-soul-$(date +%Y%m%d-%H%M%S)"
cd "$REPO_DIR"
export PATH="/home/kevin/.local/bin:$PATH"
git fetch origin main --quiet
git checkout -q main && git reset --hard origin/main
git checkout -q -b "$BR"
mkdir -p soul && cp "$SRC" soul/SOUL.md
if git diff --quiet && git status --porcelain soul/ | grep -q . ; then :; fi
if ! git status --porcelain | grep -q .; then echo "SOUL 無變更，不開 PR"; exit 0; fi
git add soul/SOUL.md
git commit -m "sync: reviewer SOUL.md from profile ($(date +%F))"
git push -u origin "$BR"
gh pr create --title "sync: reviewer SOUL.md $(date +%F)" --body "由 sync_soul.sh 自動產生：profile SOUL → repo 鏡像。" --add-reviewer edwei-2021
echo "PR opened: branch $BR"
