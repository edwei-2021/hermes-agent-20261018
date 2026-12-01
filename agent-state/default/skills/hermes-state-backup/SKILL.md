---
name: hermes-state-backup
description: Use when 備份/恢復 H 自身狀態（skills、cron、記憶、設定）到 GitHub repo。
metadata:
  hermes:
    tags: [backup, restore, disaster-recovery, github]
    category: devops
---

# Hermes 狀態備份（家備份）

本機 `~/.hermes` 是活體，`https://github.com/edwei-2021/hermes-agent-20261018`
的 `agent-state/` 分支目錄是離線備份（Ed 12-01 指示：新 skills/相關更新都進 repo，
機器壞了能照 `agent-state/RESTORE.md` 重建 H）。

## 日常同步（正典路徑，勿手動重發名）

- 手動/驗證：`bash ~/.hermes/scripts/hermes_home_sync.sh`（冪等；無變化靜默）。
- 排程：cron `hermes-home-sync`（87c94ccd04a8，週一 03:30 no_agent），有 push 才報 TG Home。
- 工作 clone：`~/hermes-agent-20261018`（scratch 會被清，勿放 scratch）。

## 備份範圍（教訓）

- 收：skills（排 `.hub/`——內有 53M index-cache）、cron/jobs.json、memories、
  scripts、profiles 衛星（SOUL/config/skills/memories/cron/scripts/plugins/hooks/skins）、
  config（只含 env **名稱**引用，無密鑰值）、data 狀態檔（<1MB，排報告 md/池/日誌）、
  systemd units、本機補丁＋installed commit。
- 禁：`.env`/secrets/auth.json（任何情況下不進 git，腳本內建 secret 掃描會中止推送）、
  對話歷史 state.db、大資料池（可重建，登記表=data/pool_registry.json）、每日報告 md（正典在 ~/HousePurchase 等任務目錄）。
- 坑：`find -size -1M` 按單位進位只命中 0 字元檔→用 `-size -1000000c`；
  `find -exec rm` 會被 hardline 拦截→用明確 glob `rm -f`。
- cron jobs.json 含 last-run 時間戳，每次同步難免小 drift commit，正常。

## 災後重建

照 `agent-state/RESTORE.md`：clone repo → checkout patches/installed_commit.txt →
apply local-patches.patch → uv sync → 還原 ~/.hermes → Ed 重建 .env（名稱清單在
config/env-var-names.txt）→ systemd → gh device flow 重登 → 驗證清單（含「記憶快照
可能落後，向 Ed 報到問現行任務狀態」）。

## 新裝東西後

新 skill/profile/系統服務：確認在同步範圍内（profiles 目錄清單是 glob 自動涵蓋；
systemd unit 名字必須 hermes-* 才會被 `cp hermes-*` 收進去），然後跑一次同步腳本。