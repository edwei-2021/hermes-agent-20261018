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
| `tasks/` | `~/{Task*,purchase,HousePurchase,tw-writing,共同任務A,CommonTasks}` | 任務目錄設定與腳本（排除原始資料大檔/快取/密鑰檔名/＞500k）。大資料池正典在 `/mnt/d/h-data/`；任務池鏡像每日增量在 `/mnt/d/h-data/task-data-mirror/`，新机需另外搬 |
| `install.sh` | — | **新機器一鍵安裝**：環境檢查→缺件先問再補裝→裝 hermes→復原狀態（人工項：密鑰/快照/Windows 排程）；`--preflight` 只檢查 |
| `patches/` | `git -C ~/.hermes/hermes-agent diff` | 本機程式碼補丁＋安裝 commit 記錄 |

## 刻意不放的東西

- **密鑰**（`.env`、profile secrets、auth.json）— 任何情況下都不進 git。
  需要重建的變數名稱清單見 `config/env-var-names.txt`。
- **資料池**（door.db、lvr-cache、geo_pool、ur-pool，>1GB）— 可重建，
  方法見各 tw-* skill；清單見 `data/pool_registry.json`。
- **對話歷史 / state.db / sessions** — 機器本地且含個資，不在備份範圍。
- **每日報告產出 md** — 正典在 `~/HousePurchase`、`~/TaskTaipei` 等任務目錄。

## 更新方式

`~/.hermes/scripts/hermes_home_sync.sh`（排程每週跑一次，有變化才 commit）。
