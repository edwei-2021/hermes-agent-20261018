#!/usr/bin/env bash
# ============================================================
# H（Hermes Agent）新機器完整安裝＋狀態復原腳本
# 用法：bash install.sh            （完整流程，每一步先問再動）
#       bash install.sh --preflight （只做環境檢查，不裝任何東西）
# 順序鐵律：環境全部確認沒問題，才會開始安裝 hermes 與復原。
# ============================================================
set -uo pipefail
REPO="edwei-2021/hermes-agent-20261018"
TARGET="$HOME/hermes-agent-20261018"
S="$TARGET/agent-state"
UPSTREAM_URL="https://github.com/NousResearch/hermes-agent"
PREFLIGHT_ONLY="${1:-}"
log(){ printf '\n== %s\n' "$1"; }
ask(){ printf '%s [y/N] ' "$1"; read -r a </dev/tty; case "$a" in [Yy]*) return 0;; *) return 1;; esac; }
die(){ printf '\n中止：%s\n' "$1"; exit 1; }

log "0-1 系統檢查"
grep -qi microsoft /proc/version && echo "偵測到 WSL ✓" || echo "⚠ 不是 WSL——WSL 專屬步驟會跳過，其餘照跑"
[ -f /etc/os-release ] && . /etc/os-release && echo "發行版：${PRETTY_NAME:-unknown}"
FREE_GB=$(df -BG "$HOME" | awk 'NR==2{gsub("G","",$4); print $4}')
{ [ -n "${FREE_GB:-}" ] && [ "${FREE_GB:-0}" -lt 5 ]; } && die "$HOME 磁碟剩餘 ${FREE_GB}G < 5G"
echo "磁碟剩餘 ${FREE_GB}G ✓"

log "0-2 systemd（hermes gateway 必須）"
if [ "$(ps -p 1 -o comm=)" = "systemd" ]; then
  echo "systemd ✓"
else
  echo "systemd 未啟用。需在 /etc/wsl.conf 加 [boot] systemd=true，再於 Windows 執行 wsl --shutdown"
  if ask "要我現在寫入 /etc/wsl.conf？"; then
    if grep -q '^\[boot\]' /etc/wsl.conf 2>/dev/null; then
      sudo sed -i '/^\[boot\]/a systemd=true' /etc/wsl.conf || die "寫入失敗"
    else
      printf '[boot]\nsystemd=true\n' | sudo tee -a /etc/wsl.conf >/dev/null || die "寫入失敗"
    fi
    die "已寫入 systemd=true。請在 Windows 執行 wsl --shutdown 重開 WSL，再重跑本腳本"
  else
    die "systemd 是必要條件，中止"
  fi
fi

log "1 必要套件檢查"
MISS=()
for b in git curl rsync python3 tar unzip; do
  command -v "$b" >/dev/null || MISS+=("$b")
done
python3 -c 'import sys; sys.exit(0 if sys.version_info>=(3,10) else 1)' 2>/dev/null || { echo "Python 需 ≥3.10（現：$(python3 -V 2>&1)）"; MISS+=(python3); }
if [ "${#MISS[@]}" -gt 0 ]; then
  echo "缺少：${MISS[*]}"
  ask "用 apt 自動安裝？（需要 sudo）" || die "請先手動安裝後重跑"
  sudo apt-get update -qq && sudo apt-get install -y -qq "${MISS[@]}" || die "apt 安裝失敗"
else
  echo "必要套件齊全 ✓"
fi
curl -sfI https://github.com >/dev/null 2>&1 || die "無法連線 github.com，檢查網路/proxy"
echo "網路 ✓"
[ "$PREFLIGHT_ONLY" = "--preflight" ] && { echo "（preflight 完成：環境 OK）"; exit 0; }

log "2 工具安裝（uv / gh / gitleaks）"
if ! command -v uv >/dev/null && [ ! -x "$HOME/.local/bin/uv" ]; then
  ask "安裝 uv（hermes 需要）？" && curl -LsSf https://astral.sh/uv/install.sh | sh
fi
export PATH="$HOME/.local/bin:$PATH"
grep -q '.local/bin' ~/.bashrc 2>/dev/null || echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
if ! command -v gh >/dev/null; then
  ask "安裝 GitHub CLI 到 ~/.local/bin？" || die "gh 是必要工具"
  ghver=$(curl -fsIL https://github.com/cli/cli/releases/latest | grep -i '^location' | sed 's#.*/tag/v##' | tr -d '\r')
  curl -fsSL -o /tmp/gh.tgz "https://github.com/cli/cli/releases/download/v${ghver}/gh_${ghver}_linux_x64.tar.gz" || die "gh 下載失敗"
  tar -C /tmp -xf /tmp/gh.tgz && mkdir -p ~/.local/bin && cp /tmp/gh_*/bin/gh ~/.local/bin/ && chmod +x ~/.local/bin/gh
fi
if ! command -v gitleaks >/dev/null; then
  ask "安裝 gitleaks（備份掃描用，建議裝）？" && { glv=8.30.1; curl -fsSL -o /tmp/gl.tgz "https://github.com/gitleaks/gitleaks/releases/download/v${glv}/gitleaks_${glv}_linux_x64.tar.gz" && tar -C /tmp -xf /tmp/gl.tgz && cp /tmp/gitleaks ~/.local/bin/ && chmod +x ~/.local/bin/gitleaks; }
fi

log "3 GitHub 認證與複製備份 repo"
gh auth status >/dev/null 2>&1 || { echo "請照提示完成 gh 登入"; gh auth login -h github.com -p https; }
[ -d "$TARGET/.git" ] || gh repo clone "$REPO" "$TARGET"
git -C "$TARGET" fetch -q origin
git -C "$TARGET" checkout -q origin/main -- . 2>/dev/null || git -C "$TARGET" checkout -q main
[ -f "$S/RESTORE.md" ] || die "複原檔不在 $S，確認 repo 最新 PR 已合併"

log "4 安裝 hermes-agent（上游＋本機補丁）"
if [ ! -d "$HOME/.hermes/hermes-agent" ]; then
  ask "開始 clone 上游 hermes-agent 並安裝？" || die "中止"
  git clone "$UPSTREAM_URL" ~/.hermes/hermes-agent || die "上游 clone 失敗"
  BASE=$(cat "$S/patches/installed_commit.txt" 2>/dev/null || echo)
  if [ -n "$BASE" ] && git -C ~/.hermes/hermes-agent cat-file -e "${BASE}^{commit}" 2>/dev/null; then
    git -C ~/.hermes/hermes-agent checkout -q "$BASE"
  else
    echo "⚠ installed_commit($BASE) 上游找不到（可能是當時本機 SHA），改用最新 main；補丁若有衝突會提示"
  fi
  if [ -s "$S/patches/local-patches.patch" ]; then
    git -C ~/.hermes/hermes-agent apply --3way "$S/patches/local-patches.patch" \
      || echo "⚠ 補丁套用有衝突，手動解衝突後再跑 setup"
  fi
  ( cd ~/.hermes/hermes-agent && ./setup-hermes.sh ) || die "setup-hermes.sh 失敗"
else
  echo "hermes-agent 已存在，跳過安裝"
fi

log "5 復原 H 狀態（設定/skills/profiles/cron/systemd）"
ask "覆蓋復原 agent-state 到 ~/.hermes？（既有檔案先備份 .bak-日期）" || die "中止"
BK=".bak-$(date +%Y%m%d%H%M)"
for f in config.yaml profile.yaml channel_directory.json; do
  src=""; [ -f "$S/config/$f" ] && src="$S/config/$f"
  [ -n "$src" ] || { [ -f "$S/default/$f" ] && src="$S/default/$f"; }
  [ -n "$src" ] || continue
  [ -f "$HOME/.hermes/$f" ] && cp "$HOME/.hermes/$f" "$HOME/.hermes/$f$BK"
  cp "$src" "$HOME/.hermes/$f"
done
mkdir -p ~/.hermes/skills ~/.hermes/scripts ~/.hermes/memories ~/.hermes/cron ~/.hermes/data ~/.hermes/profiles
rsync -a "$S/default/skills/"  ~/.hermes/skills/  --exclude=.locks --exclude=.usage* --exclude=.curator_ledger*
rsync -a "$S/default/scripts/" ~/.hermes/scripts/
rsync -a "$S/default/memories/" ~/.hermes/memories/
[ -f "$S/default/cron/jobs.json" ] && cp "$S/default/cron/jobs.json" ~/.hermes/cron/jobs.json
for p in "$S"/profiles/*/; do
  [ -d "$p" ] || continue
  n=$(basename "$p"); mkdir -p ~/.hermes/profiles/"$n"
  rsync -a --exclude=state.db --exclude=sessions "$p" ~/.hermes/profiles/"$n/"
done
rsync -a "$S/data/" ~/.hermes/data/ 2>/dev/null
rsync -a "$S/tasks/" ~/ --exclude=.locks --exclude=.usage* --exclude=.curator_ledger* 2>/dev/null
mkdir -p ~/.config/systemd/user
cp "$S"/systemd/hermes-* ~/.config/systemd/user/ 2>/dev/null
loginctl enable-linger "$USER" 2>/dev/null || echo "⚠ 手動執行：loginctl enable-linger $USER"

log "6 密鑰（不進 git，必須人工）"
echo "依 $S/config/env-var-names.txt 名稱清單，將各值放入："
echo "  ~/.hermes/.env（主）＋ ~/.hermes/profiles/{invest,reporter,rewriter,scanner,watchdog,sysops}/.env"
echo "  TG bot token ×5、LINE channel access token、LINE token 檔 → ~/.hermes/line-token.json"
echo "  GitHub：建議建 fine-grained PAT（僅限 $REPO、無 Administration）後 gh auth login"
ask "密鑰已放好，繼續？" || echo "可稍後補放再執行第 8 節"

log "7 資料層（D 碟／快照）"
if [ -d /mnt/d/h-data ]; then
  mkdir -p ~/.hermes/cache ~/.hermes/data
  ln -sfn /mnt/d/h-data/pools/geo_pool ~/.hermes/cache/geo_pool
  ln -sfn /mnt/d/h-data/pools/rentpool ~/.hermes/data/rentpool
  echo "D 碟池 symlink ✓"
  echo "對話歷史回補：照 RESTORE.md 第 3 節（先 systemctl --user stop hermes-gateway → 解 tar → 清 WAL/SHM → 再啟動）"
else
  echo "⚠ 未偵測到 /mnt/d/h-data——池與快照需從舊機/外接盤手動搬移（README「已知缺口」）"
fi

log "8 啟動與驗證"
systemctl --user daemon-reload
systemctl --user start hermes-gateway.service 2>/dev/null || echo "⚠ 啟動失敗：journalctl --user -u hermes-gateway"
sleep 5
if systemctl --user is-active --quiet hermes-gateway.service; then
  echo "gateway ✓"
  hermes send -t "telegram:-1004465846558" "新機復原完成測試" 2>/dev/null \
    && echo "hermes send ✓（TG Home 應收到）" || echo "⚠ hermes send 失敗，查 token / PATH"
else
  echo "⚠ gateway 未起，排查後重跑本節"
fi
echo "完成。剩餘人工項：對話快照歸還、各機器人實測、Windows 開機自動拉起 WSL 排程"
