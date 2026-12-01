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
- 工作 clone：`~/hermes-agent-20261018`（scratch 會被清，勿放 scratch）。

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

照 `agent-state/RESTORE.md`：clone repo → checkout patches/installed_commit.txt →
apply local-patches.patch → uv sync → 還原 ~/.hermes → Ed 重建 .env（名稱清單在
config/env-var-names.txt）→ systemd → gh device flow 重登 → 驗證清單（含「記憶快照
可能落後，向 Ed 報到問現行任務狀態」）。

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
- 调 Ed 備 D 碟：cron h-data-backup-reminder 週一 09:00→TG Home。

## 新裝東西後

新 skill/profile/系統服務：確認在同步範圍内（profiles 目錄清單是 glob 自動涵蓋；
systemd unit 名字必須 hermes-* 才會被 `cp hermes-*` 收進去），然後跑一次同步腳本。