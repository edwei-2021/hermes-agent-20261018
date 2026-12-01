# RESTORE — 機器壞了如何把 H 重建回來

前置：Ubuntu/WSL、git、uv、Python 3.12+。需要 Ed 手上的密鑰（清單見
`config/env-var-names.txt`：Telegram bot token、LINE channel secret、模型
API key 等）。

## 1. 裝 hermes-agent 本體

```bash
mkdir -p ~/.hermes
git clone <本 repo> ~/.hermes/hermes-agent
cd ~/.hermes/hermes-agent
git checkout $(cat <repo>/agent-state/patches/installed_commit.txt)
git apply <repo>/agent-state/patches/local-patches.patch   # scratch TTL 72h 補丁
uv sync   # 依 pyproject.toml 裝依賴
```

## 2. 還原狀態

```bash
S=<repo>/agent-state
rsync -a $S/default/skills/   ~/.hermes/skills/
rsync -a $S/default/scripts/  ~/.hermes/scripts/
rsync -a $S/default/memories/ ~/.hermes/memories/
cp $S/default/cron/jobs.json  ~/.hermes/cron/
cp $S/config/config.yaml $S/config/profile.yaml $S/config/channel_directory.json ~/.hermes/
rsync -a $S/profiles/         ~/.hermes/profiles/
rsync -a $S/data/             ~/.hermes/data/
```

注意：`rsync` 只補不回刪除——若 `~/.hermes` 已有舊資料先比對。

## 3. 密鑰（Ed 手動）

按 `config/env-var-names.txt` 重建 `~/.hermes/.env` 與各 profile 的 secrets
檔。注意：衛星 profile 不得持 Telegram token（duplicate_credential 會 fatal）。

## 4. systemd 服務

```bash
cp $S/systemd/* ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now hermes-gateway hermes-line-tunnel hermes-asr-daemon
systemctl --user enable hermes-purchase-catchup.timer hermes-boot-status.service
```

## 5. 對外連線重新綁定

- GitHub：`~/.local/bin/gh auth login`（device flow，裝法見 agent-evolution 紀錄：
  官方 release tarball 解壓到 ~/.local/bin，免 sudo）。
- LINE 隧道：hermes-line-tunnel.service（webhook → 本機 :8646），驗證
  `journalctl -u hermes-line-tunnel`。
- Telegram：確認 gateway 日誌有 connected；群組 ID 都在 memories 內。

## 6. 資料池與對話歷史（D 碟區，Ed 有手動備份的話直接還原）

若 D 碟（或 Ed 的外接備份）還在：
- 資料池正典已在 `/mnt/d/h-data/`（pools/geo_pool、pools/rentpool、geo/door.db、
  lvr-cache、ur-pool）；`~/.hermes/cache/geo_pool`、`~/.hermes/data/rentpool`
  是**符號連結**指向那裡——重建後補做這兩個 symlink 即可跳過重抓。
- 對話歷史快照：`/mnt/d/h-data/h-state-snapshots/h-state-*.tar.gz`（每日 04:10，
  留 7 份；含各 profile 的 state.db 線上備份＋sessions＋memories＋cron＋data）。
  解開後把 `state.db` 放回 `~/.hermes/` 對應位置、sessions/ 解到對應目錄，
  對話歷史可回到snapshot當時（落後窗口≤1天）。注意：live DB 不可直接搬 D 碟跑
  （WSL drvfs 9p 檔案鎖不可靠會 corruption），只能走快照還原。

若 D 碟也沒了，池依下列方式重建：`data/pool_registry.json` 是池登記表；
- 門牌定位庫 door.db、lvr 租賃/實價池、都更池 → 見 tw-auction-property-scan /
  tw-property-listing-scan / tw-urban-renewal-research skills
- 池政策：只准更新禁刪；動工前查新鮮度閘。

## 7. 驗證清單

1. `date` 對時；`systemctl --user status hermes-gateway`
2. `hermes send -t telegram:-1004465846558 "H 回來了"` 送達 TG 群
3. LINE Home 收到測試訊息
4. `~/.local/bin/gh auth status` ✓；`gh repo list` 見 edwei-2021 repo
5. cron jobs 全數載入（`jobs.json` 逐條核對）
6. 向 Ed 報到，問現行任務狀態——記憶快照可能落後實際對話
