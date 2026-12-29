# freqtrade-261207 分析報告（2026-12-07）

repo：edwei-2021/freqtrade-261207 ＝ freqtrade/freqtrade 上游 develop 的 1:1 fork（compare: identical, ahead_by 0），版本 2026.11-dev，**零自訂程式碼**。本機：~/CryptoResearch/freqtrade（venv：~/CryptoResearch/ft-venv，Python 3.14.9）

## 它是什麼
成熟開源加密交易機器人框架（Python，ccxt 接交易所，官方支援 Binance 現貨/合约）：
- 資料：download-data 指令直接抓交易所 K 線（本地已實抓 BTC/ETH 1h×120 天成功）
- 回測：含手續費/滑點/OHLC 保守撮合，輸出 Sharpe/Calmar/期望值等完整指標
- 策略＝一個 Python 類別（populate_indicators/entry/exit），易植入自製特徵
- hyperopt 參數掃描、FreqAI 機器學習模組、dry-run 紙上交易、Telegram/WebUI 控制
- 上游開發活躍（develop 分支），升級快

## 實測（本机、真資料、含 0.1% 手續費）
- 安裝：py3.14 venv `pip install -e .` 成功；`freqtrade --version` OK
- download-data：Binance 現貨 BTC/ETH 1h 正常下載（無地理封鎖）
- backtesting（2026-09-01→12-07，內附 SampleStrategy）：27 筆、**-5.91%**（同期市場 **-40.91%**）、Sharpe -2.24
  → 樣板策略本身無意義，證明的是「資料→策略→含費回測→報告」管線在本機全鏈可用
  → 附帶觀察：近三個月大盤跌四成，與 1206A 監控的 BTC ~$46.5k 一致，處於深度空頭制度

## 對我們 crypto 任務的幫助
1. **補上缺失的驗證閘門**：任何策略點子（動能、均值回歸、HCMR 式模型）都要先過「統計檢視→freqtrade 含費回測（分timerange樣本內/外）」才准進 dry-run。HCMR 那種無成本回測的缺口就是它填。
2. **Dry-run 紙上交易**：不下錢驗證策略的實時表現。
3. **研究資料層**：download-data 可當 BTC/ETH 1h 正典池來源。
4. 邊界（不做）：
   - 實盤交易=需交易所 API key＋真錢＋風控，現階段不碰（freqtrade 官方也警告教育用途）
   - 監控告警仍歸 1206A；freqtrade 的 Telegram 控制用獨立 bot token，不接現有群
   - 上游變動快→pin 版本（11a3d48）求可重現

## 踩坑記錄
- python3.12 缺 ensurepip（無 python3.12-venv 套件）→ 用 hermes toolchain py3.14.9 venv，freqtrade requires >=3.12 相容
- 最小 config 需自備 pairlists、entry_pricing、exit_pricing，否則 backtest 啟動報 KeyError
