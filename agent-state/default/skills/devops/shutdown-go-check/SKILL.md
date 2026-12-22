---
name: shutdown-go-check
description: Use when Ed 說要關機/去睡，確認可以安全關機並回報.
version: 1.0.0
author: H
license: MIT
metadata:
  hermes:
    tags: [ops, shutdown, cron, git]
    category: devops
---

# 關機前綠燈檢查（Ed 要休息時）

## When to Use

- Ed 說「要關機／去睡／先到這裡，確認可以關機」。
- 1206B 關機提醒前後、或任何要建議 Ed 關機的場合。

逐項**實查**後才回「可以關」，查不動的誠實列出來。

## 步驟（依序，全部用工具實查，不憑記憶）

1. **工作樹**：對每個進行中 repo `git status --porcelain`＋`git status -sb`——髒檔或未推 commit 先收尾（推 push 需在場回合；推不了就明說「只差 push，開機先補」）。未推工作以 `git -C <repo> branch -vv` 逐 repo 判，勿用 `git log --branches --not --remotes` 計數。
2. **在飛的工作**：無進行中子代理／背景建置／輪詢迴程；有 CI 等外部終態未到的，先輪詢到終態或明確標示未完成。
3. **排程**：讀 `~/.hermes/cron/jobs.json` **＋各 profile 的 cron/jobs.json**，逐支看 enabled/state 實際值：paused／disabled→關機無損；enabled 且 next_run 落在關機時段→逐支標「會跳過一次，有無阻害、能否日後補」，勿讓它靜默消失。
4. **進度落帳**：把當日里程碑寫進記憶／任務目錄，關機後下次 session 才重得錨點（搭配既有規則：開工前 date＋mtime 重新錨定）。記憶區接近滿、patch 屢次因超額失敗時（工具連續報 stop retrying）：立即改落任務目錄 `RESUME-<date>.md`（各倉現行 SHA、open PR 數、等誰回什麼、下次開工第一件事、排程現況），並在回報裡誠實標「記憶區滿，以檔案代替」——不可因寫不進記憶就略過落帳。
5. **回覆**：先結論（可以關／不能關＋原因），再短列已驗證項，末行給「下次上線第一件事」。Ed 用語音問→語音回。

## Pitfalls

- 「未推 commit」誤報：PR 走 squash 合併後，本地分支上的原始 commit SHA 不在遠端，`git log --branches --not --remotes` 會把它們全算成未推——內容已在 main＝無損殘枝，不影響關機；判準看 `branch -vv` 的 upstream（`[origin/x: gone]`∕內容已併入 main＝可留）。shell 迴圈掃多目錄時每個 repo 前重設累計變數，否則非 repo 目錄頂著上一筆殘值全成假陽性。
- 排程狀態憑記憶宣稱「都停了」→漏看別 profile 還排著的 job，關機靜默跳過。只認 jobs.json 實查值。
- 週期性 cron（週刷類）錯.once 通常無害，但要**主動講**「隔日會跳過一次、之後補跑即可」，讓 Ed 自己決定要不要開機跑。
