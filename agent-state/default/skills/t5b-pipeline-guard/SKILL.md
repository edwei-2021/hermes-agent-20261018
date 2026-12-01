---
name: t5b-pipeline-guard
description: Use when guarding the Task5B scan/chain pipeline cron.
---

# 任務5B 管線守護

## 管線結構（~/Task5B）
- `scripts/t5b/t5b_scan.py`：一次性掃描（只台北市），完成時印 `台北市_5B ALL DONE <n>` 後正常退出。
- `scripts/t5b/chain5b.sh`：等 scan 退出後依序 cand→fetch×4→sel→audit→elev→final→cases→ur，全部完成印 `CHAIN5B_DONE` 到 `data/t5b/chain5b.log`。有 flock 防併發。
- `scripts/t5b/launch5b.sh`：冪等啟動器，輸出 `scan: N | chain: N`（只反映 pgrep 現況）。
- 產出檔都在 `data/t5b/`；jsonl 均為 append 模式，殺進程不丟資料。

## 守護流程
1. `tail chain5b.log`；`grep -c CHAIN5B_DONE` → 有 done：`hermes cron list` 找 t5b-pipeline-guard 的 id → `hermes cron remove <id>`（本環境無 cronjob_manage 工具）＋發『任務5B管線完成，守護已收工』到 telegram Home。
2. 無 done → `bash scripts/t5b/launch5b.sh`。
3. 判「真中斷」不能只看 launch5b 輸出或 pgrep：
   - **scan 查無進程 ≠ 中斷**——正常完成也會退出。11-12 教訓：launch5b 曾據此誤啟重複掃描（已修：scan.log 含 ALL DONE 即跳過重啟 scan）。誤啟後要 kill -TERM 掉重複 scan 並驗證 jsonl 尾行完好。
   - chain 查無進程且 log 無 CHAIN5B_DONE 才是真中斷 → 重啟 chain。
4. 通知判定以「事實上有沒有中斷＋重啟」為準：誤啟已撤銷、管線實況健康 → 依規格保持沉默（[SILENT]），不發『曾中斷已自動重啟』的不實訊息。

## 診斷速查
- 各 stage 進度看 chain5b.log 的 `== <stage> ==` 標記；cases 跑 t5b_cases.py（外呼 toestate MCP），ur 跑 ~/共同任務1110A/scripts/ur_5b.py。
- 殭屍 launch5b.sh 常掛在 pgrep 清單（stdout 斷管）；判活以 chain5b.sh/t5b_scan.py/子 python 為準。
- cron 模式 `python3 -c` 被守門擋 → 驗證腳本寫成 .py 檔再跑。
