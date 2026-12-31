# hermes-crypto-strategy

加密貨幣「預測 → 檢核 → 升版」的自我改善機制版本庫。現為 Telegram 群「加密貨幣投資」的 1206A 監控（每 5 分鐘檢查、60 分鐘 ±0.5% 先觸邊預估、20 分鐘/0.5% 回報）提供策略層。

## 鐵律（自我改善閉環的定義）
1. **每個機制版本給版號**：`v1, v2, …`，一版一 tag，`versions/vN/` 內必含 `MECHANISM.md`（機制）＋ `RESULTS.md`（成效）＋ `code/`（快照）。
2. **升版閘門**：新作法一律先在 `research/` 離線回測，與現行版**同批樣本對打**；Brier（主指標）顯著較佳才准升版。不顯著 → 記錄駁回＋數據，假設保留在 backlog。
3. **成效口徑固定**：3 類 Brier（↓）、可靠度分箱、argmax 命中率（僅參考，因類別不平衡會高於隨機）、紙上交易損益（扣 0.1% 單边費，**不用真錢**）。
4. **退場機制**：上線版連續 14 天 Brier 落後前一版 → 出回退報告，由 Ed 決定回退。
5. 版本切換＝先 repo 後線上（`~/.hermes/profiles/invest/scripts/crypto_report.py` 只跟隨已發布版）。

## 版本索引
| 版號 | 日期 | 狀態 | 機制一句話 | Brier(BTC/ETH 60日回測) | argmax命中(參考) | 紙上損益(0.15門檻) | 差異 |
|---|---|---|---|---|---|---|---|
| [v1](versions/v1/) | 2026-12-11 | 基準（機制存於 v2 池 A1） | 近2日1分棒原始歷史頻率 | 0.1754／0.2064 | 59%／48%（離線）；線上 39.4% n=132 | −6.8pp／−14.7pp（門檻太低，見 RESULTS） | 基準線 |
| [v2](versions/v2/) | 2026-12-11 | **線上（池）** | 演化池：3活體 A1/A2/A3＋挑戰者 N*，記存活時數、配對 z≥2＋n≥300＋池齡≥7天 才汰換（Ed 核准） | 池賽進行式（見 v2 RESULTS） | 同左口徑滾動记分 | 交易層規則不變 | 推播仍 A1 至第一次汰換決定 |

## 目錄
- `engine/` — 評估核心：`pool.py`（演化池四成員預估，純 stdlib 線上共用）、`score_pool.py`（池记分＋存活時數＋汰換判定）、`pool_state.json`（名單與齡）、`baseline90d.json`（A2 先驗）、`backtest.py`（版本對打）、`offline_pool_check.py`（新成員入池驗證）、`fetch_1m.py`（資料）、`score.py`／`daily_digest.py`（日報）
- `research/` — 假設 backlog 與實驗紀錄（採納/駁回都留檔）
- `versions/` — 各版機制、成效、程式快照

## 資料與執行
- 1 分棒 90 日快取：`fetch_1m.py`（Binance 公開 API，正典存在本機 `~/CryptoResearch/strategy/`，repo 不收大檔）
- 回測：`python3 engine/backtest.py <sym>_1m.csv`
- 每日摘要 cron：08:30 投遞 TG 加密貨幣投資群（命中率/Brier/紙上損益＋落後預警）
