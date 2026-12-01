# ROLLBACK — 各層備份怎麼回滾

| 層 | 位置 | 回滾方法 |
|---|---|---|
| 技能/設定/cron/任務腳本 | GitHub main 的 commit 歷史 | `git checkout <舊commit> -- agent-state/` 或 revert 該 merge commit；每次合併都是一個可回滾點（PR 有變更清單） |
| 未合併的同步 | `agent-state-sync` 分支的 PR | 不合併即不生效；PR 描述含 diff 摘要 |
| 對話歷史/ live DB | `/mnt/d/h-data/h-state-snapshots/`（每日、留 7 份） | 解 tar，`state.db` 放回原位（先停 gateway）；live DB 絕不直接跑在 /mnt 9p 碟上 |
| 資料池 | `/mnt/d/h-data/`（symlink 指正典） | 直接用；毀損依 skills 內重建法重抓 |
| hermes-agent 本體 | installed_commit.txt + local-patches.patch | checkout 該 commit → apply patch |
| 密鑰 | 不入 git（僅 env-var-names.txt 清單） | Ed 依清單重建 `.env` |

緊急直推 main（繞過 PR）：先解除 branch protection，推完恢復：
`gh api -X DELETE repos/edwei-2021/hermes-agent-20261018/branches/main/protection`
`gh api -X PUT  repos/edwei-2021/hermes-agent-20261018/branches/main/protection -f ...`（見 sync skill）
