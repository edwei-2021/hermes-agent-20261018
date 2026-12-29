# hermes-project-reviewer

Project Reviewer（研究計畫審查 Bot）的定義與成果檔 repo。對應 Hermes profile `reviewer`，TG 交付進「研究計畫審查」群。

## 這裡放什麼
- `soul/` — profile 的 SOUL.md 備份（身份與審查守則；**正本是 `~/.hermes/profiles/reviewer/SOUL.md`**，這裡經 sync 腳本單向鏡像）
- `reviews/` — 審查成果檔，命名 `YYYYMMDD-主題slug.md`；一律经审查→rewriter 台灣化→交付覆核後歸檔
- `scripts/` — 維護腳本（sync_soul.sh：profile SOUL → 本 repo，開 PR）

## 規則
- 所有更新走 PR，禁直推 main；合併點＝回滾點。
- 審查報告引用計畫原文要帶出處；查證失敗要寫明查證失敗，禁編造文獻／數據／法規。
- 機密（計畫未公開內容若涉 NDA）不入 repo：只做本地交付，由 Ed 逐案決定。

## 關聯
- profile：`~/.hermes/profiles/reviewer/`（無 TG token，互動經 gateway profile_routes 路由）
- 台灣化：交 `hermes -p rewriter`（文件用模式），流程見 skill `tw-rewrite-bot-ops`
