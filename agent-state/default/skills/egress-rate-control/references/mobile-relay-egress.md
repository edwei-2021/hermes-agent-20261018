# 裝置中繼＝第二出口 IP（手機自律擷取＋檔案交件）

被標的是「行為量＋IP」，換一支未標記的出口 IP（手機 4G/5G）即可分流；中繼裝置**不是放開限速的藉口**——它必須自帶與本機同規的紅線，否則同一行為特徵一樣被標。屬合規灰色地帶，需 Ed 逐案拍板（本機制 12-23 已獲准用於 591 售掛）。

## 架構（三段，全部現成件）
1. **裝置端擷取器**（Android Termux，純 stdlib Python，零相依）：端點／參數逐字對齊本機正典 adapter；紅線內嵌（日額上限、目標頁數＝門檻＋重試餘裕、每分請求率＋抖動、403/401 熔斷階梯到頂停手等人）；狀態檔記錄 date/pages/breaker_until，跨日自動重置。
2. **交件走 Telegram bot**：日批次 gz（30 欄×~220 頁 ≈ 數 MB，遠低於單檔 20MB 上限）；零新依賴、免 OAuth 續期（Google Drive 需 token 續期＝多一個斷點）。檔名契約 `591sale-<device>-<YYYYMMDDTHHMMSSZ>.jsonl.gz`，首行 `batch-meta`（device/ts/pages/rows/schema 版號）。
3. **本機收件器**：檔名守衛 regex → 驗證 meta → 逐行包 datacore envelope `{key,payload}` 入**獨立池**（手機來源物理隔離，如 `t03_591phone`，禁混入本機池以免跨來源覆寫歷史）→ 產報告 → 搬 processed/。去重靠 datacore 對 key 的 upsert 語意。

## 現存實作位置（591 售掛）
- 手機端：`~/Task1222A/scripts/mobile/phone_591_sale.py` ＋ `README-termux.md`
- 收件器：`~/Task1222A/scripts/receive_phone_drop.py`（池 `t03_591phone`，DB 正典 `/mnt/d/h-data/datacore`，`PHONE_RELAY_DB` 可覆寫）
- 契約＋紅線推導正典：`~/Task1222A/HANDOFF-SPEC.md`

## 必守紀律（踩過的坑）
- **手機必須用行動數據**：跟家用连同一支 WiFi＝同一出口 IP，兩邊加總照樣爆單 IP 日額——交件前確認手機不在家用 WiFi。
- **Termux 用 F-Droid 版**：Play 版背景排程會被系統殺掉。
- **Bot token 只進裝置端 600 純值檔**（如 `~/.phone591/bot_token`），不進程式碼、不進聊天室、不進 git。
- **可測性**：腳本內所有常數函式（`http_get/now_iso/load_state/save_state/upload`）一律模組層可綁定 → 測試用 `import module as M; M.http_get = fake` 即可注入假 responses，端對端測分頁／熔斷／交件不用打真站。狀態與輸出目錄**必走環境變數覆寫**，否則測試把假批次寫進真實 processed/reports（已踩）。
- 逐日狀態：目標頁數用 `while pages < TARGET`（配 totalRows 收斂 complete），熔斷中整輪不出手、log 印 until 時間戳而非當下時間。
- 收件器測試**必用暫設 DB**（覆寫變數指 scratch DB），並用 `dc.revisions(pool, key)` 驗證入庫——datacore 沒有 `fetch()`。

## 額度口徑
各出口 IP 獨立計日額（本機 b591 250／手機同規 250），但「每日 ≥200 頁」是**單 IP 合計口徑**的定案只約束該 IP 自身——新增出口後總量翻倍前需再對過 Ed 的門檻语义與被標風險（同站多出口＝同行為特徵雙 IP，站方可升級成指紋層封鎖）。