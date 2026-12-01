# agent-state — H 的狀態備份

這是 Hermes agent（H）的「可恢復狀態」快照：就算這台 WSL 機器整個壞掉，照
`RESTORE.md` 的步驟就能把 H 重新養回來。

## 內容

| 目錄 | 來源 | 說明 |
|---|---|---|
| `default/` | `~/.hermes/{skills,scripts,memories}` + `cron/jobs.json` | 主 profile 的技能、腳本、記憶、排程定義 |
| `profiles/<name>/` | `~/.hermes/profiles/<name>/` | 衛星 profile（invest/reporter/rewriter/scanner/watchdog）的 SOUL、config、skills、memories、cron、scripts、plugins |
| `config/` | `~/.hermes/config.yaml` 等 | 全域設定（只含 env 變數**名稱**引用，不含密鑰值） |
| `data/` | `~/.hermes/data/` 小檔 | 狀態檔（比價清單、看門狗基線、pool_registry、fab_bounds…） |
| `systemd/` | `~/.config/systemd/user/hermes-*` | gateway / line 隧道 / 看門狗服務單元 |
| `patches/` | `git -C ~/.hermes/hermes-agent diff` | 本機程式碼補丁＋安裝 commit 記錄 |
| `tasks/` | `~/Task*`、`~/HousePurchase`、`~/purchase`、`~/CommonTasks`、`~/共同任務A`、`~/tw-writing` | 各任務的腳本、設定、報告產出（單檔 ≤500k；raw 抓取快取 `.html`/底線 scratch/大資料檔排除） |

## 刻意不放的東西

- **密鑰**（`.env`、profile secrets、auth.json）— 任何情況下都不進 git。
  需要重建的變數名稱清單見 `config/env-var-names.txt`。
- **資料池**（door.db、lvr-cache、geo_pool、ur-pool，>1GB）— 可重建，
  方法見各 tw-* skill；清單見 `data/pool_registry.json`。
- **對話歷史 / state.db / sessions** — 不入 git（個資＋大檔）；但每日快照存
  D 碟 `/mnt/d/h-data/h-state-snapshots/`（見 `RESTORE.md` §6＋`ROLLBACK.md`）。
- **每日報告產出**（~/.hermes/data 下）— 任務目錄內的報告則隨 `tasks/` 收錄。

## 更新方式（Ed 12-01：一律走 PR）

`~/.hermes/scripts/hermes_home_sync.sh`（排程每週跑，有變化才推）→ 推
`agent-state-sync` 分支並開/更新一號 PR；**main 受 branch protection 保護，
不直推**。合併＝一個可回滾點，回滾方法見 `ROLLBACK.md`。
