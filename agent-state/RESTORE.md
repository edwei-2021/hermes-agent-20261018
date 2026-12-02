# RESTORE — 機器壞了如何把 H 重建回來

前置：Windows + WSL2、git、uv（`curl -LsSf https://astral.sh/uv/install.sh | sh`）、
rsync、Python 3.12+、`hermes` CLI 進 PATH（uv sync 後 `uv tool` 或 repo 內 entry point
裝到 `~/.local/bin`，之後所有 hermes/gh 指令都用絕對路徑或先 export PATH）。
需要 Ed 手上的密鑰（清單見 `config/env-var-names.txt`：Telegram bot token、LINE
channel secret、模型 API key 等）。
**開始前確認舊實例已停**——新舊兩個 gateway 共用同一 bot token 會 getUpdates 409。

## 0. WSL 與備份 repo（一切之前）

> **一鍵入口**：環境檢查＋缺件補裝（先問再裝）＋安裝＋復原全自動——
> ```bash
> git clone https://github.com/edwei-2021/hermes-agent-20261018 ~/hermes-agent-20261018
> bash ~/hermes-agent-20261018/agent-state/install.sh             # 完整流程
> bash ~/hermes-agent-20261018/agent-state/install.sh --preflight # 只檢查環境
> ```
> 腳本蓋不住的人工項（結尾會列）：密鑰值放入、對話快照歸還、Windows 端開機拉起 WSL。
> 以下手動步驟為對照與疑難排解用。

```bash
# Windows 端（PowerShell）：
wsl --shutdown
# 確認 /etc/wsl.conf 有 [boot] systemd=true（備份在 config/wsl.conf，cp 過去），重開 WSL

# WSL 內：
loginctl enable-linger $USER        # 沒有它，user service 只在登入 session 存活
# Windows 工作排程器建開機啟動 `wsl.exe -e true`（或 .wslconfig，備份在 config/）

export PATH="$HOME/.local/bin:$PATH"
# 裝 gh：官方 release tarball 解壓到 ~/.local/bin（免 sudo）
gh auth login   # device flow（先於一切需要讀私庫的步驟）
gh repo clone edwei-2021/hermes-agent-20261018 ~/hermes-agent-20261018
S=~/hermes-agent-20261018/agent-state
```

## 1. 裝 hermes-agent 本體

```bash
mkdir -p ~/.hermes
git clone "$(cat $S/patches/upstream_url.txt)" ~/.hermes/hermes-agent
cd ~/.hermes/hermes-agent
# installed_commit 若在本機 commit 過會不存在於 upstream——改用 changed_files.txt＋
# local-patches.patch 套到 upstream 最接近的 commit：
git checkout "$(cat $S/patches/installed_commit.txt 2>/dev/null || echo main)"
git apply $S/patches/local-patches.patch   # 含 UNTRACKED: 標記行時先過濾
uv sync
mkdir -p ~/.hermes/cron ~/.config/systemd/user   # 新機器不一定存在
```

## 2. 還原 git 層狀態

```bash
rsync -a --delete $S/default/skills/   ~/.hermes/skills/
rsync -a --delete $S/default/scripts/  ~/.hermes/scripts/
rsync -a --delete $S/default/memories/ ~/.hermes/memories/
cp $S/default/cron/jobs.json  ~/.hermes/cron/
cp $S/config/config.yaml $S/config/profile.yaml ~/.hermes/
cp $S/config/channel_directory.json ~/.hermes/ 2>/dev/null || true
rsync -a --delete $S/profiles/ $S/data/ ~/.hermes/  # --delete：壞檔不會復活
ln -s /mnt/d/h-data/pools/geo_pool  ~/.hermes/cache/geo_pool
ln -s /mnt/d/h-data/pools/rentpool  ~/.hermes/data/rentpool
```

## 3. 對話快照覆蓋（先於啟動服務！）

若 D 碟或外接備份在：解開最新 `h-state-*.tar.gz`（GFS：日 7／週 4／月 6），
**先確保 gateway 未跑**，`state.db` 放回原位並**刪除同目錄殘留的
`state.db-wal`、`state.db-shm`**（舊 WAL 套到新 DB 會毀損），sessions/memories/cron/data
以較新者為準覆寫。live DB 不可直接搬 /mnt 9p 碟跑——只能走快照還原。
git 層與快照層衝突時：memories/cron/data 以快照為準（較新），skills/scripts 以 git 為準。

## 4. 密鑰（Ed 手動）

按 `config/env-var-names.txt` 重建 `~/.hermes/.env` 與各 profile 的 secrets 檔。
衛星 profile 不得持 Telegram token（duplicate_credential fatal）。

## 5. systemd 服務（先 enable 不啟動）

```bash
cp $S/systemd/* ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable hermes-gateway hermes-line-tunnel hermes-asr-daemon \
  hermes-purchase-catchup.timer hermes-boot-status.service
# timer/catchup 類先不要 --now：狀態可能落後 1 天，立即跑會重複發通知/重複動作
```

## 6. 對外連線綁定

- LINE 隧道：cloudflared binary ＋ `~/.cloudflared/*.json` 憑證（Ed 手上）；
  隧道網址若變，去 LINE Developers 更新 webhook URL。驗證 `journalctl -u hermes-line-tunnel`。
- Telegram：確認 gateway 日誌 connected；群組 ID 都在 memories 內。

## 7. 啟動與驗證

```bash
systemctl --user start hermes-gateway hermes-line-tunnel hermes-asr-daemon
systemctl --user start hermes-purchase-catchup.timer   # 驗證通過後才啟動 timer
systemctl --user list-timers; systemctl --user --failed
```

1. `date` 對時；`systemctl --user status hermes-gateway`
2. `hermes send -t telegram:-1004465846558 "H 回來了"` 送達 TG 群
3. LINE Home 收到測試訊息
4. `~/.local/bin/gh auth status` ✓
5. cron jobs 全數載入（`jobs.json` 逐條核對）
6. **暫停 hermes-home-sync cron**，確認重建狀態正確後才恢復（否則立即同步會把
   半成品狀態推上 repo）
7. 向 Ed 報到，問現行任務狀態——記憶快照可能落後實際對話

資料池：正典在 `/mnt/d/h-data/`（pools/geo_pool、pools/rentpool、geo/door.db、
lvr-cache、ur-pool）。任務資料池鏡像（各任務 jsonl/db/pkl/xlsx 每日增量）在
`/mnt/d/h-data/task-data-mirror/`——append 型歷史，來源下架後重抓救不回。若全沒了依 skills 重建：門牌庫 door.db、lvr 租賃/實價池、
都更池 → 見 tw-auction-property-scan / tw-property-listing-scan /
tw-urban-renewal-research skills。池政策：只准更新禁刪；動工前查 `data/pool_registry.json`
新鮮度閘。注意：池含來源已下架的歷史物件，重抓救不回已下架部分——D 碟池備份別省。
