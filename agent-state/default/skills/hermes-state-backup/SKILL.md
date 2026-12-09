---
name: hermes-state-backup
description: Use when 備份/恢復 H 自身狀態（skills、cron、記憶、設定）到 GitHub repo。
version: 1.0.0
author: H
license: MIT
metadata:
  hermes:
    tags: [backup, restore, disaster-recovery, github]
    category: devops
---

# Hermes 狀態備份（家備份）

## When to Use

- 動到 skills/profiles/cron/systemd 後要鞏固到遠端；或被要求「備份/恢復 H」。
- 災後重建（機器壞了）。

本機 `~/.hermes` 是活體，`https://github.com/edwei-2021/hermes-agent-20261018`
的 `agent-state/` 分支目錄是離線備份（Ed 12-01 指示：新 skills/相關更新都進 repo，
機器壞了能照 `agent-state/RESTORE.md` 重建 H）。

## 日常同步（正典路徑，勿手動重發名）

- 手動/驗證：`bash ~/.hermes/scripts/hermes_home_sync.sh`（冪等；無變化靜默）。
- **PR 流程（Ed 12-01 指令：所有更新走 PR，不直推 main）**：sync 只推
  `agent-state-sync` 分支＋**每次留 `sync-YYYYmmddHHMMSS` tag**（force-push 蓋不掉回滾錨）
  並開/更新 PR；tree 與上次推送相同則跳過不重複推；合併由 Ed 決定。
  main 有 branch protection（enforce_admins）。
- **治理（2026-12-01 外部稽核後）**：H 現用 Ed 的 device-flow token＝admin scope，
  理論上能自併 PR／關保護／碰 Ed 全部 repo——**故 H 永不自行合併 PR、永不動 branch
  protection**；緊急直推 main 僅 Ed 本人操作（DELETE protection→push→PUT 回，見 ROLLBACK.md）。
  待辦：Ed 換發僅限本 repo、無 Administration 的 fine-grained PAT 給 H。
- 回滾語意坑：`git checkout <舊commit> -- agent-state/` 不會刪新增檔（overlay 語意），
  用 `git restore --source=… --staged --worktree`；回滾後先停 sync cron＋live 端
  `rsync --delete`，否則下次同步把回滾抵銷。每週提醒附未合併 PR 清單。
- 排程：cron `hermes-home-sync`（87c94ccd04a8，週一 03:30 no_agent），有 push 才報 TG Home。
- **歸屬（12-06 sysops 拆分後）**：home-sync、狀態快照、D 碟備份提醒、1206B 等系統層排程正典在 `~/.hermes/profiles/sysops`（cron jobs.json＋`scripts/`）；default 同名腳本已凍結勿改。衛星 cron 於 gateway 重啟後才受服務，交付以 prompt 內 `hermes send`（default 憑證）投 TG Home。
- 工作 clone：`~/hermes-agent-20261018`（scratch 會被清，勿放 scratch）。
- **工作區文件会被 sync 抹掉**：sync 收尾 `checkout main + reset --hard origin/main`，
  大量刪除守衛中止時也 `git checkout -- agent-state`——未 commit 的 RESTORE/ROLLBACK
  編輯都會回舊版。改完根目錄文件先確認 sync 已把它 commit 進分支再跑；跑完要看新版
  用 `git checkout origin/agent-state-sync -- agent-state/RESTORE.md agent-state/ROLLBACK.md`。
- 偵測既有 PR 用 `gh pr list --repo R --head <branch> --json number,url`（`gh pr view` 沒有 `--head`，會靜默走到 pr create 撞「already exists」）。
- **合併前必驗 PR head 內容，不信本地記憶**：曾發生 sysops 拆分落地程序用內嵌模板重寫 run_*.sh，把先前 sed 的改道（TG Home 目標）蓋回舊值→快照带舊值進 PR；`git show <PRhead>:<path>` 抽验關鍵行才合併。同理本機改檔若遇上可能的遷移/部署重跑，隔日要再 grep 一次現行檔。
- 掃描器附大量刪除防呆：單次將刪 >200 檔即中止（來源目錄意外為空／掛載丟失時救你）；
  全歷史重掃用 `gitleaks detect --log-opts="--all"`，結果只認路徑含 `agent-state/` 的
  命中（hermes-agent 上游測試假鑰會命中上千條，先過濾再判讀）。

## 備份範圍（教訓）

- 收：skills（排 `.hub/`——內有 53M index-cache）、cron/jobs.json、memories、
  scripts、profiles 衛星（SOUL/config/skills/memories/cron/scripts/plugins/hooks/skins）、
  config（只含 env **名稱**引用，無密鑰值）、data 狀態檔（<1MB，排報告 md/池/日誌）、
  systemd units、本機補丁＋installed commit、`agent-state/tasks/`（各任務目錄的
  腳本/設定/報告，單檔≤500k，排 jsonl/db/pkl/zip/xlsx/log/圖）。
- 禁：`.env`/secrets/auth.json（任何情況下不進 git；進 git 的每組 rsync 都帶機密
  檔名排除 .env/*.pem/*.key/*credential*/*token*.json/*cookie*/auth.json/.netrc）。
  掃描器=gitleaks 主掃＋regex 備援（含 sk-ant/sk-proj/GOCSPX- 等帶連字號格式；
  純 `sk-[A-Za-z0-9]{32,}` 會漏這些），命中即中止並清理工作區。`data/` 收集用
  副檔名白名單（json/yaml/txt/csv/md＜1MB），不用裸 size 篩（二進位 grep -I 看不到）。
- 坑：`find -size -1M` 按單位進位只命中 0 字元檔→用 `-size -1000000c`；
  `find -exec rm` 會被 hardline 拦截→用明確 glob `rm -f`；rsync `--exclude=**/_*`
  前必先 `--include=**/__*__*`，否則 `__init__.py` 一起被吃掉；set -euo pipefail 下
  任何 grep 無命中會靜默中止整支腳本→全部 `|| true`。
- cron jobs.json 含 last-run 時間戳，每次同步難免小 drift commit，正常。

## 災後重建

照 `agent-state/RESTORE.md`（順序不可亂）：WSL 前置（/etc/wsl.conf systemd＋linger）→
裝 gh＋`gh auth login`→ clone 備份repo 才拿得到文件→ hermes-agent 本體（upstream_url
＋installed_commit，commit 不在 upstream 時以 changed_files.txt 為準）→ git 層還原
（rsync --delete）→ **對話快照覆蓋先於啟動服務**（停 gateway、清 state.db-wal/-shm）→
Ed 重建 .env → systemd enable（不 --now，catchup timer 验证过后才start）→ 驗證清單
→ 確認前暂停 hermes-home-sync（否则半成品狀態被推上repo）→ 向 Ed 報到問現行任務狀態。

## 大資料層（D 碟，Ed 手動備份）

- 靜態池正典已集中 `/mnt/d/h-data/pools/`（geo_pool、rentpool），原路徑
  （~/.hermes/cache/geo_pool、~/.hermes/data/rentpool）為 symlink→正典路徑不變。
- 教訓：live SQLite（state.db）不可搬到 /mnt 9p 碟跑——鎖不可靠會 corruption；
  改 `h_state_snapshot.sh`（cron h-state-snapshot-daily 04:10）用 python sqlite3
  .backup（唯讀 uri＋timeout 60＋integrity_check）＋tar 主與所有衛星的
  sessions/memories/cron/data → /mnt/d/h-data/h-state-snapshots；GFS 輪替日 7/週 4/月 6；
  先 .part 再 gzip -t 驗證；成功靜默、失敗才輸出→TG（deliver telegram）。
  快照全在同一顆 D 碟：D 若與 C 同顆硬碟＝同陪葬，異地靠 Ed 手動備份。
  池含來源已下架的歷史物件，「可重建」只對現存資料成立——D 碟池備份別省。
- 任務資料池鏡像：`/mnt/d/h-data/task-data-mirror/`（h_state_snapshot.sh 每日增量
  rsync 各任務目錄的 jsonl/db/sqlite/pkl/xlsx——append 型歷史，來源下架後重抓救不回，
  git 層有意不收這些檔，此鏡像是唯一保護）。
- 调 Ed 備 D 碟：cron h-data-backup-reminder 週一 09:00→TG Home（含快照新鮮度 >26h ⚠️）。

## 新裝東西後

新 skill/profile/系統服務：確認在同步範圍内，然後跑一次同步腳本。
profiles 收錄清單在 hermes_home_sync.sh 曾是硬編名單（12-06 建 sysops 後 12-07
才發現漏收，已改 glob `~/.hermes/profiles/*/`）；教訓：新建 profile 後務必驗
`ls agent-state/profiles/` 有它，別信清單自動涵蓋。systemd unit 名字必須
hermes-* 才會被 `cp hermes-*` 收進去。