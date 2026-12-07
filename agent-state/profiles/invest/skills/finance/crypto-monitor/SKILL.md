---
name: crypto-monitor
description: 加密貨幣推送回報、MA與買賣點估計、手續費損平計算。Use when BTC/ETH 監控或交易成本估算。
version: 1.0.0
author: invest-profile
license: MIT
metadata:
  hermes:
    tags: [finance, crypto, binance, cron]
    category: finance
---

# 加密貨幣監控與估算

## When to Use
循環推送 BTC/ETH 價格與動能（現行 1206A：`scripts/crypto_report.py`、cron `66ccdc42e9b1`）、算 MA、估 12h/24h 買賣點、回答手續費損平問題。

## 資料源（全部免金鑰）
- Binance 公開 API：`api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=5m&limit=N`（陣列欄位序：0開盤時間ms,1open,2high,3low,4close,5volume；interval 1m~1d，limit≤1500）；`/api/v3/ticker/24hr` 給 24h 高低與漲跌。
- ETH/BTC 相對強弱直接用 `symbol=ETHBTC` 現貨對，其波動比對美元小一半，門檻與區間不可套用個別幣數字。
- CoinGecko 作價格備援。5–10 分鐘頻率不會觸發限流。

## 循環推送任務骨架（使用者要求「跑到我說停」的標準做法）
1. script-only cron：`no_agent=true`、`deliver=origin`、排程依使用者頻率（改頻率用 cronjob_manage action='update' 改既有 job，勿新建重疊排程）。
2. 靜音閘門：腳本開頭讀 `macro/<name>_until.txt`，時間過期或缺檔就 exit 不輸出（cron 空輸出＝不推播）。**停止＝往檔寫過去時間，保留 cron 以便日後再啟動**；截止設 2030 代表無限跑。
3. 動能歷史附到 `macro/<name>_hist.json`，每次跑 append。
4. **百分比觸發閘門＋心跳降頻**（使用者要求「變化<0.5%就20分鐘才報」的標準做法）：cron 照使用者指定頻率跑（如 */5），狀態存 `macro/<name>_push_state.json`｛基準價,ts,skips｝。每 tick 與上次「已推播」基準比：|Δ|≥門檻→推播且標「超過基準$X 的門檻%」；未觸發 skips+1 且空輸出靜音；skips 達上限（如 4＝20分）發定期回報。**僅觸發推播才重設基準價**；心跳推播不重設基準（使用者 12/06 明示修正），讓慢性漂移累計到門檻才觸發，心跳只重置 skips 計數。測試必跑四路徑：首次/靜音/觸發/心跳（心跳後要驗證基準價未變）。

## 動能/MA 計算紀律
- **動能視窗以時間戳查歷史（取最早且已超過 N 分鐘的資料），不可「回推 N 筆推送」**——推送間隔一改（5→10 分），回推筆數的 5分/1時/4時 標籤全部錯位。改頻率時同步檢查此處與輸出標籤。
- MA 一律本地由 klines 算：盤中短線用 5m 棒 MA3/5/10/20、1h MA5/MA20、日線 MA5/10/20；日線最後一根是未完成当日K，輸出須標註。
- 機械式判讀（使用者硬性要求）：只有全部視窗同向才給方向，否則標「分歧」；禁止綜合分數與無依據方向預測；結尾標非投資建議。

## 1小時±0.5%觸達預估＋自動檢核（12/06 加，使用者要求）
- 預估：取近 2 日 1 分棒（klines 分頁拉 startTime/endTime），對每個起點走後视 60 分鐘找「先碰 base+0.5% 還是 base-0.5%」（同根K兩邊都碰以收盤歸屬），三類（up/dn/none）歷史頻率即預估；寫入時登記 `macro/crypto_pred.json`（ts、基準價、probs）。
- 檢核：之後任一 tick（含靜音 tick，閘門靜音時不可提前 exit，要先跑檢核）發現預估滿 1 小時，用實際 1 分棒同演算法算 first_touch，比較預估優勢側→發「✅ 預測檢核」報告；done 紀錄 6 小時後除汰。
- 必附註記：歷史頻率≠機率保證；命中率只有長期累積有意義。驗證方法：把 pred 的 ts_num 往回填 1 小時再跑即可測檢核路徑。
- Pitfall：1 分棒 2 日×2 檔≈每推播 tick 多 6 次 curl＋~30萬步掃描，只在推播 tick 算，別放進每 5 分鐘必跑的靜音路徑。

## 買賣點估計（12h/24h 最佳賣點/買點）
1. 抓 1h klines `limit=1500`（~62 天）。2. 對每根棒算「未來 12/24 棒的 max/min/last 相對該棒收盤的 %」。3. 全部樣本取中位數＋P25/P75 當賣點（未來高分布）/買點（未來低分布）估計，另附滾動 realized vol（24 棒）。
- 必附註記：這是「視窗內曾touch到的極值分布」，不是方向承諾；實際掛單成交常只能吃到區間一半；樣本若落在單邊崩盤段，分布會偏（跌幅中位>漲幅中位）。

## 手續費損平（Binance VIP0）
| 市場 | 單邊費率 | 來回損平毛漲幅 |
|---|---|---|
| 現貨 | 0.100% | >0.200% |
| 現貨+BNB折抵 | 0.075% | >0.150% |
| 合約 taker | 0.050% | >0.100%（另有資金費率/清算風險） |
| 合約 maker | 0.020% | >0.040% |
- **門檻永遠是「毛漲幅% ≥ 來回費率」，不是固定美元數**。使用者問「$500 要差價超過 $2.5 嗎」類問題：0.5% 是漲幅（以 BTC 現價換算每顆漲幅美元數），部位增值＝部位金額×漲幅、扣來回手續費才是淨得——先拆「漲幅×部位金額」再答。
- 隱形成本另列：Convert 匯差、鏈上提幣費；BNB 折抵需帳戶持 BNB。

## Pitfalls
- **URL 含 %XX 跳脫（Yahoo `2379%2ETW` 等）時不可用 Python `%` 字串格式化**（`%2E` 被吃成格式符號報錯）——改用字串串接或 f-string。
- Binance klines 回傳是陣列不是物件，用 index 取值；開盤時間為毫秒。
- 壓縮摘要/舊報告繼承的現價錨視同未驗證，交付前重抓（跨技能通則）。
