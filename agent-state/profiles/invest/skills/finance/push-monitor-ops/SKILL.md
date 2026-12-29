---
name: push-monitor-ops
description: 推送監控 cron 操作：改頻率、暫停/恢復、事件閘門↔定時回報改造與假時間測試清理。
version: 1.0.0
author: invest-profile
license: MIT
metadata:
  hermes:
    tags: [finance, cron, monitoring, telegram]
    related_skills: [condition-watch, crypto-monitor, risk-alert, stocks]
---

# 推送監控腳本與 cron 操作

## When to Use
使用者要求調整定期推送（改頻率、暫停/恢復某推送、「定時回報即可」類回報模式變更），或要改造 us_track／stock_track 這類「cron 每 N 分跑腳本→有輸出才推 Telegram」的監控。

適用 invest-profile 的 cron→script→Telegram 推送家族：us_track（美股）、stock_track（台股盤中）、crypto_report、condition_watch、risk_scan、1127A 報告。各腳本內部細節見各自 skill；本 skill 管「改排程／改推送模式／測試」的通用紀律。

## 改頻率／暫停／恢復標準流程
1. 一律先 `cronjob_manage list`（或 `hermes cron list`）確認 job_id、schedule、目前 [paused]/[enabled] 狀態與 last_run——不猜 id。
2. 改頻率＝update schedule。**update 不會 implicit resume**：paused 的 job update 後回傳仍 `enabled:false`，要恢复推送必須另發 `action=resume`，交付前用 `hermes cron list | grep -A8 <name>` 驗證狀態標與 next_run 合理。
3. 同一腳本拆成晝夜兩班（台北 21-23 與 0-5）或冬夏令兩班（22:10 與 21:10）的排程**必須成對修改**，漏一班就會頻率不一致。
4. 暫停任何報告要連帶暫停其 companion jobs：盤中追蹤的每日「武裝」job、盤前報告的「開機補跑」job——否則留下「報告停了、companion 照樣送同一份」的漏洞。反之，**只寫本地檔、不推 Telegram 的靜音存檔 job（分時存檔、競價 log）不必停**——不打擾使用者，且資料是日後回測/撮合估算的來源；暫停範圍以「使用者看到的推送」為準並在回報裡講清楚哪些還在跑。
5. 使用者重複下同一指令（「暫停X」又講一次）→ 先查狀態，已暫停就回報「已於幾點暫停、未再觸發」，不重發操作。

## 事件閘門模式 → 定時回報模式（使用者：「定時回報即可」）
- 先 read_file 整個腳本找齊閘門邏輯：reasons 閘門（價動≥門檻/狀態變）、新聞 RSS＋seen 去重集、心跳時間條件、收盤強制推送。改完逐項確認讀取與寫入都刪乾淨（狀態檔可留檔不再讀寫）。
- 保留：交易時段自判（如 ET 09:30-16:00 含 DST 換算）、整份清單輸出、tick CSV 存檔、收盤那則強制乙次並標（收盤）、盤外空輸出讓 cron 靜音。
- 每則標（定時）、收盤那則標（收盤）；MA20 上下與漲跌旗標保留為純標記，不再是觸發條件。
- **使用者對其提供清單的美股追蹤定案偏好＝定時回報快照（12/23 起每 10 分，兩班排程成對改；無事件閘門、無新聞推播），且每檔附「未來2小時」透明投票研判（規則見 references/intraday-forecast.md）；舊事件閘門版已被否決，勿擅自重建。**

## 假時間測試必做清理
- importlib import 腳本＋monkey-patch 時間函數（如 et_now）注入假時間，是驗證推送輸出格式最快的方法；但強制執行會把假時間戳的 tick 列 append 進 tick CSV、並可能改寫 push-state。
- 測完立即 glob 各 tick 檔（如 `macro/us_track_ticks_*_<假日期>.csv`）刪除以假時間戳（如 `12:00:00,`）開頭的列，逐檔確認清乾淨再交付——髒 tick 會污染日後量能推算。
- 紀律：patch 腳本 → 假時間實測輸出格式 → 清理假資料 → 才 update/resume cron。推播直達使用者的 job 不可以未實測的輸出格式上線。

## 失敗通知判讀（「Restart-safe cron worker exited with status -15 after adopting...」）
-15＝SIGTERM 被外部終止（宿主關機/睡眠、LLM 服務重啟連帶殺 worker），非腳本邏輯錯誤；通知說「副作用未知」時必須實測再回報：
1. `hermes cron runs <id>` 看那筆 run 的時間與狀態；`ls -lt cron/output/<id>/` 看輸出檔——0 字節檔＝被接管的未完成執行，無內容即無推送。
2. 驗副作用：grep gateway.log 該 job 的 delivery 記錄找最後成功時刻；errors.log 同時間窗找 Connection error（宿主 LLM 端點掛的旁證）。「無 delivery 記錄」才敢說沒推過、無重複風險。
3. `curl` LLM 端點＋`hermes cron list` 確認 job enabled 與 next_run 合理，即讓下一次排程自然跑，不手動補跑（補跑會與當晚定時推送疊成兩份）。
4. 同因連續多晚掛才提示查 Windows 夜間電源策略；單次重啟事故只解釋＋回報缺報範圍。

## 盤中走向研判與盤前快照
「猜未來 N 小時走向」類需求：用透明投票信號（每項＋1多/-1空，≥2 偏多、≤-2 偏空、其餘盤整，信號原文附在推送裡），符合使用者「客觀可檢核、無黑箱分數」要求。規則與盤前快照抓法見 references/intraday-forecast.md。

## 推送亂碼事故與出口防護（1228 us-preopen）
- 事故形态：報告引用新聞時貼了 Google News 跳轉連結（news.google.com/rss/articles/<~15KB base64 token>），整份回覆被 Telegram 切成 6 則，第 2～6 則全是 base64 字牆。使用者看到的就是亂碼，不是排程壞掉。
- 硬性防護（已上線）：invest profile 外掛 `plugins/garbage-filter/`，掛 `transform_tool_result`＋`transform_llm_output` 兩鉤子，硬刪：news.google.com/rss/articles URL、base64 data-URI、>300字 md 連結、>500字裸 URL。新裝外掛用 `hermes plugins enable <name>` 會熱重載（回「active in the running gateway now」＝免重啟 gateway）。
- 軟性防護（已寫進 us-preopen/us-preopen-summer 指令的「連結紀律」）：禁 Google News 跳轉連結與 >300字 URL；查不到原始來源就只給「標題＋網站名＋時間」。
- 若推送又出現亂碼字牆：先 `hermes plugins list` 確認 garbage-filter 仍 enabled，再查 `cron/output/<job_id>/` 最新輸出檔內有無 `QUFBQU`／`base64,` 字樣定位來源段落。

## Pitfalls
- Python `%` 字串格式化遇到中文標籤或裸 `%`（「跌>=10% 後」）拋 ValueError，scratch 一律 f-string（詳見 stock-deep-analysis Pitfalls）。
- 改推送行為前不讀腳本直接改 cron 頻率＝只改了一半：使用者要的常是「回報模式」變更（閘門↔定時、加研判欄位），先確認再動手。
- 給「走向猜測」時同步標明資料延遲（Yahoo 延遲 10-15 分）與時窗（預測標註涵蓋哪個時段），並保留翻轉檢核條件（如「VWAP 上＋破開盤區上」雙信號）供後續報告逐次更新。
