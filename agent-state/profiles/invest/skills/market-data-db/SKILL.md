---
name: market-data-db
description: 建/維護回測用 OHLCV 資料庫。Use when 1201A 維運、抓分鐘K、查期貨歷史。
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Finance, MarketData, Backtest, SQLite, Yahoo, TAIFEX]
    category: finance
    related_skills: [stocks, tw-market-flow]
---

# 回測資料庫（免費源 OHLCV 檔庫）

## When to Use
- 1201A 任務維運：擴大標的、補洞、檢查入庫品質、改排程
- 需要台股/美股/指數/期貨的分鐘級或日級歷史資料（建檔、回測、導出）
- 查台指期貨（TXF）歷史行情或評估免費資料源可行性

把台股個股、美股、指數、期貨的 K 棒存成可回測的 SQLite 檔庫，靠每日 cron 增量累積超過免費窗口限制的資料。

## 現成資產（invest profile，勿重建）
- DB：`~/.hermes/profiles/invest/data/market_data.db`（bars: symbol/interval/ts/dt/OHLCV，PK(symbol,interval,ts)；fut_daily: 期貨日線含 session 一般/盤後）
- 腳本：`~/.hermes/profiles/invest/scripts/market_db.py`，模式 `backfill | sync | status`；加標的＝改檔頭 `SYMS` 清單再跑 backfill
- Cron（no_agent script-only，deliver local，catch_up）：`1201A-db-tw` 週一至五 14:10、`1201A-db-us` 09:10
- 設計文件：`data/README_1201A.md`（universe、邊界都要同步維護此檔）

## 免費源窗口上限（實測，決定「能回填什麼」）
| interval | 可回看 | 每次 sync 重抓 |
|---|---|---|
| 1m | ~7–8 天 | 7d |
| 5m / 15m | ~60 天 | 30d / 60d |
| 60m | ~730 天 | 30d |
| 1d | 多年（5y 起跳） | 2mo |

**規則：sync 重抓窗口 > 排程間隔 → 重疊自動補洞**（漏跑幾天自癒）。1m/5m 歷史無法一次回填多年，只能自建档日起逐日滾存——向使用者報告時如實標註此邊界。

## 來源規則與坑
- **Yahoo v8 chart**：`query1.finance.yahoo.com/v8/finance/chart/<url-encoded symbol>?interval=<1m|5m|15m|60m|1d>&range=<...>`；^ 開頭的符號要 URL-encode。無 ^TPEX、無台指期貨 → 櫃買指數用 `006208.TW`（TPEx50 ETF）代理並標註；美股期貨用 ES=F/NQ=F/YM=F。
- **期貨局 OpenAPI** `https://openapi.taifex.com.tw/v1/DailyMarketReportFut`：免金鑰，但 **swagger.json 顯示所有端點零參數——只回傳最新交易日**，傳 Date= 會被靜默忽略。
- **舊 HTML 端點 `taifex.com.tw/cht/3/futDailyMarketReport?date=...` 忽略 date 參數**（任何日期都回傳最新值）。坑：把查詢日期直接戳進 DB 會造成「各月填滿同一日值」的無聲污染。**任何帶 date 參數的來源，入庫前必核對回應內建的日期欄位 == 請求日期**；查證線索＝假期日（1/1）出現資料、跨月數值完全相同。發現污染：整批 DELETE（用可辨識欄位，如本例 session=''）並停用該函式、註明原因。
- 期貨歷史/分鐘級 TXF 免費管道不存在（OpenAPI 僅最新日、MIS 無期貨端點）；需要時說明須付費源（TEJ/Apify），勿謊稱可回補。
- 抓取一律 `curl -sSL --doh-url https://1.1.1.1/dns-query`（WSL DNS 間歇失效的常駐 fallback）。
- Yahoo 為授權快照非逐筆撮合級，回測需知差；逐筆級只對盤中即時源可得（見 stocks / condition-watch）。

## ghbt_* 官方系長史表（2026-12-02 自 edwei-2021/taiwan-equity-backtest-data Release 併入）
- 重建/更新：下載新 Release 的 taiwan_backtest.sqlite3.zst→解壓核 SHA→跑 `scripts/merge_ghbt.py`（冪等，先 DROP 再建）。上游每週二 10:37 台北自動出新 Release
- 個股**長史日線一律用 ghbt_daily_prices**（2004→、未調整、含退市、OHLC 可 NULL＝無有效棒）；TAIEX 用 ghbt_market_index_daily（1999→，上游月報有時間差，近期缺口用 bars ^TWII）；除權息/減資/掛牌/退市/EPS/估值=P/E/PB 用對應 ghbt_ 表
- **成交量以 ghbt 為準**：Yahoo 系統性偏低（2330 中位 0.913、2379 0.985）；**Yahoo 1d 收盤可能已被後復權調整**（6442 2022 前＝官方×0.9856，2379/2330 無）——跨股票/含除息事件回測勿用 bars 1d
- ghbt 資料截止日見 ghbt_meta；銜接策略：≤快照日 用 ghbt、之後用 bars
- **查 watchlist 外任意個股長史**：`ghbt_daily_prices WHERE symbol='<四碼純代號>'`（無板別後綴、無市場欄可辨上市上櫃）；量能欄是 **`volume_shares`（股）**，無 `volume` 欄。快照日之後要自行用 Yahoo chart 拼接，板別後綴先試错再試對（見 stock-deep-analysis 板別坑）

## 回填後的驗證（每次都要跑）
1. `market_db.py status`：各 symbol × interval 筆數、1m min/max 範圍、fut_daily 日期範圍。
2. 交叉對照：TX 近月結算 vs ^TWII 收盤同量級；fut_daily 出假日期、跨日同值即污染訊號。
3. sync 回報 `fails` 清單為空才算成功；個別符號失敗會列在 fails，不得默認全數入庫。

## 交付慣例（使用者要求）
報告只給可檢核數字（入庫筆數、日期範圍、交叉對照值）＋如實標註邊界（哪些是累計得、哪些免費源拿不到、代理關係），不給綜合評價。