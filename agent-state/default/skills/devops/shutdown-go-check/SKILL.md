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

## 硬時限（Ed 12-30 鐵則）

Ed 說要停 → **15 分鐘內完成關機準備並給最終判定**。做法：配對模型為準（帳本無孤帳＋無在飛行程＋工作樹乾淨＝直接綠），**不等 15 分鐘靜音窗**；監控 tick（no_agent 5–10m）自己會收尾，屬足跡非紅燈。
   **硬時限下在飛 session 髒了工作樹 → 強制落檔優先（於「不動別人工作區」）**：逐檔 `git add`＋commit（標明 force-save＋分支名）＋push 分支到遠端（不開 PR）再判定；回報誠實揭露「commit 之後又改的檔關機會丟、下次開機從分支續跑」——零丢失優先於工作區純淨。
   **定位在飛對話 session**：grep `~/.hermes/logs/agent.log` 近一小時 `API call|tool ` 行收集 session id（扣除自己）→ 查 `~/.hermes/state.db` 的 `sessions` 表（chat_type/chat_id/display_name/title/last_activity）定位哪個群∕哪個任務。屬 gateway 的 chat session 無法單獨殺（會連 gateway 與自己一起斷）→ 報來源請 Ed 決定。若仍有真紅燈，在時限內收尾或強制停止（補 end 標「強制收尾」），到點就提最終判定，不得拖延。

## 步驟（依序，全部用工具實查，不憑記憶）

0. **就緒腳本（正典，先看這個）**：`python3 ~/.hermes/profiles/sysops/scripts/shutdown_ready_check.py --until <明早時間>`（自己在對話中跑時加 `--self <平台名>` 濾掉自檢流量；exit 1=紅燈）。它只看**活動證據**：各 profile cron 輸出 mtime、gateway log window 內 LLM/訊息活動、strata 推論、DB wal、pending 佇列，並列關機窗內會被跳過的排程（once 標「漏跑需補」）。紅燈＝有活動在飛，先暫停來源、等一個靜音窗（預設 15 分，2×最短啟用間隔推導）複跑轉黃/綠才算數。
1. **工作樹**：對每個進行中 repo `git status --porcelain`＋`git status -sb`——髒檔或未推 commit 先收尾（推 push 需在場回合；推不了就明說「只差 push，開機先補」）。未推工作以 `git -C <repo> branch -vv` 逐 repo 判，勿用 `git log --branches --not --remotes` 計數。
2. **在飛的工作**：無進行中子代理／背景建置／輪詢迴程；有 CI 等外部終態未到的，先輪詢到終態或明確標示未完成。
3. **排程**：讀 `~/.hermes/cron/jobs.json` **＋各 profile 的 cron/jobs.json**，逐支看 enabled/state 實際值：paused／disabled→關機無損；enabled 且 next_run 落在關機時段→逐支標「會跳過一次，有無阻害、能否日後補」，勿讓它靜默消失。
4. **進度落帳**：把當日里程碑寫進記憶／任務目錄，關機後下次 session 才重得錨點（搭配既有規則：開工前 date＋mtime 重新錨定）。記憶區接近滿、patch 屢次因超額失敗時（工具連續報 stop retrying）：立即改落任務目錄 `RESUME-<date>.md`（各倉現行 SHA、open PR 數、等誰回什麼、下次開工第一件事、排程現況），並在回報裡誠實標「記憶區滿，以檔案代替」——不可因寫不進記憶就略過落帳。
5. **回覆**：先結論（可以關／不能關＋原因），再短列已驗證項，末行給「下次上線第一件事」。Ed 用語音問→語音回。

## Pitfalls

- 「未推 commit」誤報：PR 走 squash 合併後，本地分支上的原始 commit SHA 不在遠端，`git log --branches --not --remotes` 會把它們全算成未推——內容已在 main＝無損殘枝，不影響關機；判準看 `branch -vv` 的 upstream（`[origin/x: gone]`∕內容已併入 main＝可留）。shell 迴圈掃多目錄時每個 repo 前重設累計變數，否則非 repo 目錄頂著上一筆殘值全成假陽性。
- 排程狀態憑記憶宣稱「都停了」→漏看別 profile 還排著的 job，關機靜默跳過。只認 jobs.json 實查值。
- **12-26 教訓：查了 subagent∕repo∕cron enabled 就回綠燈＝假綠燈**。invest 的 us-track-evening∕latenight 每 10 分鐘真在跑（起 session、寫 DB、吃 GPU），不在 spawn-tree∕terminal 檢查範圍內，被漏掉；Ed 親眼看到投資小組在做事。根因＝把「設定沒有在排」當成「現在沒有在動」；活動有無只能靠足跡（輸出 mtime∕log∕strata∕wal），即步驟 0 腳本。
- 市場休市∕非交易時段 ≠ job 不會跑：cron 照 schedule 觸發，只是輸出空（silent）。別拿「今晚休市」當作活动在飛的解釋。
- 關機窗固定態（Ed 12-26）：本機 02:00–10:00 必關機、窗內禁排定時任務 → 就緒檢查黃燈清單理應不再出現 02–10 的常規跳過；出現＝有排程漏遷移，先遷再關。
- DB wal mtime 是 weak 訊號（gateway 重啟∕session GC 會一次碰全部 profile 的 wal）→ 腳本列 INFO，不單獨構成新紅燈；要配 cron/log 訊號交叉。
- **配對模型（Ed 12-26 定案，正典判準）**：每工作啟動記 start、結束記 end（runlog.sh，已加 pid），全配對＝直接綠、不用等靜音窗；開帳未收＝紅→收尾或強制停止（pid 已不存在＝補 end 標「孤帳結清」）。12-26 結清 9 筆 11 月歷史欠帳；腳本內建 ledger_open 檢查。配對模型的代價＝寫帳紀律必須活：任何新 agent 型 cron∕手動任務開工∕收尾都要 call runlog，否則帳本失真。
- 腳本坑（已修）：jobs.json 的 once run_at 帶 tz→與 naive now 比較拋錯被吞＝once 漏報，必 astimezone 去 tz；no_agent tick（5∼30分監控類）自己會收尾，完成超 5 分鐘列 INFO 不列紅，否則每輪必紅永不會綠；對話中的 self 流量用 inbound∕close 配對判「對話進行中」，不是一有 log 就紅。
- **`hermes cron once` 指令不存在**（靜默失敗只印 hint）→ 建任何 once/自動恢復排程一律用 cronjob_manage(action='create'，schedule=ISO 時間，純腳本用 no_agent+script)，建完必 list 回查確認排進去了。12-27 教訓：夜盤 resume 用錯指令建失敗，t1222a-drop-pull 從 01:11 掛起一整天無人發現。
- 週期性 cron（週刷類）錯.once 通常無害，但要**主動講**「隔日會跳過一次、之後補跑即可」，讓 Ed 自己決定要不要開機跑。
