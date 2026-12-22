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
- **使用者對其提供清單的美股追蹤定案偏好＝定時回報快照（每 30 分，無事件閘門、無新聞推播）；舊事件閘門版已被否決，勿擅自重建。**

## 假時間測試必做清理
- importlib import 腳本＋monkey-patch 時間函數（如 et_now）注入假時間，是驗證推送輸出格式最快的方法；但強制執行會把假時間戳的 tick 列 append 進 tick CSV、並可能改寫 push-state。
- 測完立即 glob 各 tick 檔（如 `macro/us_track_ticks_*_<假日期>.csv`）刪除以假時間戳（如 `12:00:00,`）開頭的列，逐檔確認清乾淨再交付——髒 tick 會污染日後量能推算。
- 紀律：patch 腳本 → 假時間實測輸出格式 → 清理假資料 → 才 update/resume cron。推播直達使用者的 job 不可以未實測的輸出格式上線。

## Pitfalls
- Python `%` 字串格式化遇到中文標籤或裸 `%`（「跌>=10% 後」）拋 ValueError，scratch 一律 f-string（詳見 stock-deep-analysis Pitfalls）。
- 改推送行為前不讀腳本直接改 cron 頻率＝只改了一半：使用者要的常是「回報模式」變更（閘門↔定時），先確認再動手。
