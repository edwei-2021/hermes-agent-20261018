# ROLLBACK — 各層備份怎麼回滾

| 層 | 位置 | 回滾方法 |
|---|---|---|
| 技能/設定/cron/任務腳本 | GitHub main 的 commit 歷史＋每次同步的 `sync-*` tag | `git restore --source=<舊commit> --staged --worktree -- agent-state/`（**勿用 `git checkout <舊commit> --`：它不會刪掉之後新增的檔**），或 revert merge commit；合併點與 sync tag 都是回滾錨 |
| 未合併的同步 | `agent-state-sync` 分支＋各次 `sync-*` tag | 不合併即不生效；tag 保留每次同步的完整快照，不怕分支被 force-push 蓋掉 |
| 對話歷史/ live DB | `/mnt/d/h-data/h-state-snapshots/`（日 7／週 4／月 6） | 停 gateway → 解 tar → `state.db` 放回原位**並刪除殘留 `state.db-wal`/`state.db-shm`** → 再啟動。live DB 絕不跑在 /mnt 9p 碟 |
| 資料池 | `/mnt/d/h-data/`（symlink 指正典） | 直接用；毀損依 skills 內重建法重抓（**池含已下架歷史物件，重抓救不回下架部分**） |
| hermes-agent 本體 | upstream_url + installed_commit + changed_files + patch | checkout → apply；commit 不存在於 upstream 時以 changed_files.txt 為準 |
| 密鑰 | 不入 git（僅 env-var-names.txt 清單） | Ed 依清單重建 `.env` |

## 回滾後必做（否則回滾會被抵銷）

1. **先暫停 hermes-home-sync cron**——否則下次週同步會重新收集 live 狀態，
   開一個把回滾抵銷掉的 PR。
2. live 端套用要帶 `rsync --delete`（RESTORE.md 第 2 步已含），壞掉的 skill/cron 才會真的消失。
3. 驗證恢復後才重啟 sync cron。

## 緊急直推 main（繞過 PR）

**僅 Ed 本人操作**（H 的 token 不該有 bypass 能力；見下）。步驟見 sync skill 的
「緊急程序（Ed）」節。日常不要動 branch protection。
