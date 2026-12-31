#!/usr/bin/env bash
# H 狀態 → GitHub 備份 repo（PR 制，不直推 main）
# 用法: bash ~/.hermes/scripts/hermes_home_sync.sh
set -euo pipefail
export PATH="$HOME/.local/bin:$PATH"
REPO=edwei-2021/hermes-agent-20261018
R="rsync -a --delete"
SECEX="--exclude=.env --exclude=.env.* --exclude=*.pem --exclude=*.key --exclude=*credential* --exclude=*token*.json --exclude=*cookie* --exclude=auth.json --exclude=.netrc --exclude=id_rsa --exclude=id_ed25519"
R="$R $SECEX --exclude .hub --exclude '.usage*' --exclude .locks --exclude '*.tmp' --exclude '.curator_ledger*'"
# 任務層：只收小檔原始碼/設定/報告；raw 抓取頁與 _ 開頭 scratch 不入庫。
# __init__.py 等 dunder 檔必須在 **/_* 排除前先 --include 放行（rsync 首條命中規則取勝）
RT="rsync -a --delete --delete-excluded --max-size=500k $SECEX \
  --exclude=*.jsonl --exclude=*.db --exclude=*.sqlite* --exclude=*.pkl --exclude=*.zip --exclude=*.xlsx \
  --exclude=*.log --exclude=*.png --exclude=*.jpg --exclude=*.tmp --exclude=*.bak* --exclude=*.html \
  --exclude=*.ipynb \
  --exclude=__pycache__ --exclude=node_modules --exclude=.venv --exclude=.git \
  --exclude=*-venv* --exclude=venv --exclude=freqtrade --exclude=qlib --exclude=strategy \
  --include=**/__*__* --exclude=**/_*"
# 12-29：*-venv*／freqtrade／qlib＝上游專案與venv（可重裝、非H狀態）；strategy＝hermes-crypto-strategy 私repo 正典在遠端
cd ~/hermes-agent-20261018
git fetch -q origin

# 先整層重建收集目標，來源刪掉的東西不會留在備份（根目錄文件保留）
rm -rf agent-state/data agent-state/config agent-state/systemd agent-state/profiles agent-state/tasks

# default profile
mkdir -p agent-state/default agent-state/config
$R ~/.hermes/skills/   agent-state/default/skills/
$R ~/.hermes/scripts/  agent-state/default/scripts/
$R ~/.hermes/memories/ agent-state/default/memories/
mkdir -p agent-state/default/cron
cp ~/.hermes/cron/jobs.json agent-state/default/cron/jobs.json
cp ~/.hermes/config.yaml agent-state/config/config.yaml 2>/dev/null || true
cp ~/.hermes/profile.yaml agent-state/config/profile.yaml 2>/dev/null || true
cp ~/.hermes/channel_directory.json agent-state/config/ 2>/dev/null || true
# himalaya 郵件設定（12-29 新增；只有路徑引用無密鑰值，密鑰在 secrets/ 永不進 git）
cp ~/.config/himalaya/config.toml agent-state/config/himalaya-config.toml 2>/dev/null || true

# 衛星 profiles（整體重建，刪掉的 profile 不會復活）
mkdir -p agent-state/profiles
for d in ~/.hermes/profiles/*/; do
  d=${d%/}; p=$(basename "$d"); [ -d "$d" ] || continue
  mkdir -p agent-state/profiles/$p
  for f in SOUL.md profile.yaml config.yaml watchlist.json; do
    [ -f "$d/$f" ] && cp "$d/$f" agent-state/profiles/$p/ || true
  done
  for sub in skills memories scripts plugins hooks skins; do
    [ -d "$d/$sub" ] && { mkdir -p agent-state/profiles/$p/$sub; $R "$d/$sub/" agent-state/profiles/$p/$sub/; } || true
  done
  [ -f "$d/cron/jobs.json" ] && { mkdir -p agent-state/profiles/$p/cron; cp "$d/cron/jobs.json" agent-state/profiles/$p/cron/; } || true
done

# 任務目錄（設定/腳本/報告層；資料池與 raw 檔另有 D 碟鏡像）
mkdir -p agent-state/tasks
for t in ~/Task* ~/共同任務* ~/CommonTasks ~/purchase ~/HousePurchase ~/tw-writing ~/Rebuild202612 ~/HouseDB ~/Contacts ~/LineGroups ~/ProjectReview ~/Track1122A ~/EgressGate ~/CryptoResearch; do
# 12-29 補齊（Ed 定目標：repo+h-data 足以重建 H，除密碼）：新增 Contacts/LineGroups/ProjectReview/Track1122A/EgressGate/CryptoResearch
# 不收：~/models（權重，屬 D 碟層）、~/hermes-backups（本地備份副本）、~/opamp-sky130（非 H 狀態）
  [ -d "$t" ] && $RT "$t" "agent-state/tasks/$(basename "$t")" || true
done

# 小體積狀態檔（白名單副檔名，避免二進位池/DB 進 git）
mkdir -p agent-state/data
find ~/.hermes/data -maxdepth 1 -type f -size -1000000c \
  \( -name '*.json' -o -name '*.yaml' -o -name '*.txt' -o -name '*.csv' -o -name '*.md' \) \
  -exec cp {} agent-state/data/ \; 2>/dev/null || true

# systemd units
mkdir -p agent-state/systemd
cp ~/.config/systemd/user/hermes-* agent-state/systemd/ 2>/dev/null || true
# WSL 本體設定（restore 前置要用的）
cp /etc/wsl.conf agent-state/config/wsl.conf 2>/dev/null || true
cp ~/.wslconfig agent-state/config/wslconfig 2>/dev/null || true

# hermes-agent 本機改動與已裝 commit
mkdir -p agent-state/patches
if [ -d ~/.hermes/hermes-agent/.git ]; then
  git -C ~/.hermes/hermes-agent rev-parse HEAD > agent-state/patches/installed_commit.txt
  git -C ~/.hermes/hermes-agent remote get-url origin > agent-state/patches/upstream_url.txt 2>/dev/null || true
  git -C ~/.hermes/hermes-agent status --porcelain=v1 | grep -v '^??' | cut -c4- > agent-state/patches/changed_files.txt 2>/dev/null || true
  { git -C ~/.hermes/hermes-agent ls-files -o --exclude-standard | sed 's/^/UNTRACKED: /';
    git -C ~/.hermes/hermes-agent diff --binary $(cat agent-state/patches/installed_commit.txt 2>/dev/null || echo HEAD); } \
    > agent-state/patches/local-patches.patch 2>/dev/null || git -C ~/.hermes/hermes-agent diff --binary > agent-state/patches/local-patches.patch
fi

# 環境變數名稱清單（只有名稱，值絕不入库；接受 export 前綴，全程 || true 防 pipefail 靜默中止）
ENVNAMES=$(mktemp)
{ grep -oP '^\s*(export\s+)?[A-Z][A-Z0-9_]+(?=\s*=)' ~/.hermes/.env 2>/dev/null | sed 's/export //;s/^ *//' || true
  for f in ~/.hermes/profiles/*/.env; do
    [ -f "$f" ] && { grep -oP '^\s*(export\s+)?[A-Z][A-Z0-9_]+(?=\s*=)' "$f" 2>/dev/null | sed "s/export //;s/^ *//;s|^|$(basename "$(dirname "$f")"):|" || true; }
  done; } | sort -u > "$ENVNAMES"
mv "$ENVNAMES" agent-state/config/env-var-names.txt

# ---- 密鑰掃描（gitleaks 主掃，regex 備援；命中即中止不推）----
S=agent-state
HITS=""
if command -v gitleaks >/dev/null; then
  GLJ=$(mktemp)
  if ! gitleaks detect --no-git --source "$S" -f json -r "$GLJ" >/dev/null 2>&1; then
    HITS=$(python3 - "$GLJ" <<'PY'
import json,sys
allow=("default/skills/github/","oauth-setup.md","refresh_meng.py","plugins/hermes-mobile-app-connector/tests/","plugins/google/tests/")
try: findings=json.load(open(sys.argv[1]))
except Exception: findings=[]
for f in findings:
    fp=f.get("File","")
    if not any(a in fp for a in allow): print(fp)
PY
    ) || true
  fi
  rm -f "$GLJ"
fi
if [ -z "$HITS" ]; then
  HITS=$(grep -rIlE 'gh[oupsr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{36}|sk-(ant|proj|or|svcacct)-[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9]{32,}|AIza[0-9A-Za-z_-]{35}|GOCSPX-[A-Za-z0-9_-]{20,}|xox[baprs]-[A-Za-z0-9-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY|[0-9]{9,10}:[A-Za-z0-9_-]{30,}|["'"'"']EAA[A-Za-z0-9_-]{50,}' "$S" 2>/dev/null | grep -vE 'github/|oauth-setup\.md|refresh_meng\.py|plugins/hermes-mobile-app-connector/tests/|plugins/google/tests/' || true)
fi
if [ -n "$HITS" ]; then
  echo "密鑰掃描中止本次同步：" ; echo "$HITS"
  git checkout -q -- "$S" 2>/dev/null || true
  git clean -fdq "$S" 2>/dev/null || true
  exit 2
fi

# ---- 與上次推送的分支比較；tree 相同就不重複推 ----
BRANCH=agent-state-sync
git checkout -q -B "$BRANCH" "origin/main" 2>/dev/null || git checkout -q -B "$BRANCH"
git add -A -- "$S"
if git rev-parse -q --verify "origin/$BRANCH" >/dev/null && git diff --quiet "origin/$BRANCH" -- "$S"; then
  exit 0
fi
# 大量刪除防呆（來源意外為空/掛載丟失時中止）
DELS=$(git diff --cached --diff-filter=D --name-only -- "$S" | wc -l)
if [ "$DELS" -gt 200 ]; then
  echo "中止：本次將刪除 $DELS 個備份檔（超過門檻 200），先人工確認來源是否異常"
  git checkout -q -- "$S" 2>/dev/null || true; git reset -q; git clean -fdq "$S" 2>/dev/null || true
  exit 3
fi
git commit -qm "agent-state: sync $(date '+%F %H:%M')"
# 每次都留可回滾的 tag（force-push 分支不再丟歷史錨點）
TAG="sync-$(date +%Y%m%d-%H%M%S)"
git tag "$TAG"
git push -qf origin "$BRANCH" --tags
git checkout -q main 2>/dev/null || git checkout -q master || true
git reset -q --hard "origin/main"

# PR：沒有就開，有就更新
PR_BODY=$(mktemp)
{ echo "自動狀態同步 $(date '+%F %H:%M')。回滾 tag: $TAG"; echo; echo '```'; (git diff --stat "origin/main" "$BRANCH" -- "$S" | tail -3) 2>/dev/null || true; echo '```'; } > "$PR_BODY"
if [ -n "$(gh pr list --repo "$REPO" --head "$BRANCH" --json number --jq '.[0].number' 2>/dev/null)" ]; then
  gh pr edit --repo "$REPO" "$(gh pr list --repo "$REPO" --head "$BRANCH" --json number --jq '.[0].number')" --body-file "$PR_BODY" 2>/dev/null || true
  PRURL=$(gh pr list --repo "$REPO" --head "$BRANCH" --json url --jq '.[0].url')
else
  PRURL=$(gh pr create --repo "$REPO" --base main --head "$BRANCH" --title "agent-state sync $(date +%F)" --body-file "$PR_BODY")
fi
rm -f "$PR_BODY"
echo "已推送 $TAG → PR: $PRURL（Ed 合併才算入 main）"
