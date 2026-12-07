---
name: fini-scan
description: 循環掃描 finicator 綜合壓力指數。Use when asked 綜合壓力/定時掃描/finicator 來源。
---

# fini-scan

重現 finicator16.html 綜合壓力指數（252日百分位→四組→總分），免 key 公開來源，主+備鏈式 fallback。

## 執行
- 手動：`python3 ~/.hermes/profiles/invest/skills/finance/fini-scan/fini_scan.py --json <out.json>`（約 2 分鐘）
- 歷史：同目錄 `history.jsonl`（每次 append；輸出自帶與上筆 diff）

## 台股大盤資金流（2026-11-26 加入）
- main() 內先以 subprocess 跑 `tw-market-flow/tw_market_flow.py --quiet`（timeout 280s，慢 DNS 時 150s 不夠），再讀 `macro/tw_flow.json`，輸出【台股大盤｜三大法人】文字段 + PAGE 卡片 sect=`g-tw`（新區塊「台股大盤資金流向」）
- subprocess 失敗被 except 吞掉 → tw_flow.json 無聲變舊：驗證整合是否生效要看 tw_flow.json 的 `ts` 欄位是否為本輪時間，不可只看報告有無該區塊（舊檔也會照樣渲染）
- 建議規則新增：三大法人近20日累計 ≤ -100億 → bear；≥ +100億 → bull（標註助理自訂門檻）
- 資料缺口勿藏：櫃買大盤金額無法抓、TWSE 上市個股法人金額無官方端點——tw_market_flow 文字內已自帶缺項說明
- 個股報告用：`python3 tw_market_flow.py --stock <code>`（TPEx 個股法人張數來自每日快取，逐日累積；上市個股只有大盤級）

## 動態網頁
~/.hermes/profiles/invest/macro/macro_report.html（純離線、無 CDN）開檔讀同目錄 macro_data.js；fini_scan.py 每次執行自動覆寫 macro_data.js（含 16 卡、預警組合、建議）。更新間隔=cron fini-pulse 排程（現行 0 9,13,17,21 * * 1-5），改間隔用 cronjob_manage update。交付用 zip（兩檔同目錄）。WSL 測試瀏覽器缺 CJK 字體顯示方塊屬正常，Windows 開啟正常。

## 輸出格式（使用者三次糾正後定案）
每指標：客觀統計行（現值｜距3月均值｜距1月前｜1年區間｜近一年高於現值日數）+ 「→ 意義」行（作者分區(auth_zone，門檻取自 finicator16.html)+一年位置+月方向），特殊指標附「用途」說明。
末段【投資建議(規則化推導)】：偏空/偏多事實列 + 結論，規則寫死在腳本可審計：預警3/3或HYG落後>2pp→減碼防守；實質10Y紅+VIX≥30→中性偏保守分批捡回檔；實質紅非恐慌→降β；僅恐慌→積極分批；否则中性。
禁止綜合分數入訊息（分數只存 history）。注意：% 字面值在格式化字串要 %%；auth_zone 需先乘 scale（SOFR 為 bp）。

## Cron（invest profile，皆送投資小組）
- `fini-pulse` 8a8b92439487：工作日 9/13/17/21 點，no_agent 直送腳本 stdout（動態網頁資料來源）
- `fini-weekly-trend` 7884d7a9cf93：週一 9:00 週勢
- 1127A 三時點（取代已刪除的 fini-daily-report，2026-11-27 使用者定案）：
  - `1127A-startup` 11ba9c3e7d21：`0 7 * * 1-5` catch_up；開機補觸發若已過 8:00 只回跳過訊息
  - `1127A-preopen` e2608ff25dfc：`40 8 * * 1-5`（台股 9:00 開盤，目標 8:50 前完成）
  - `1127A-postclose` 3916e78219df：`50 13 * * 1-5`（台股 13:30 收盤——使用者糾正過，勿再寫 14:30；法人資料為前一交易日，當日法人約 18:00 才公告）
  - 內容=fini_scan 完整輸出＋watchlist.json 個股統計；勿與 fini-pulse 重複刪除（pulse 是網頁資料源）
  - 報告長度與執行時間隨 watchlist 檔數線性成長；若 8:40 那輪常趕不上 8:50，先提早觸發時間，再考慮改精簡表格版（prompt 已內建「超時先推已完成部分」）
- `risk-alert` c7d4cb6a32c0：每小時 10 分，script-only

### 手動執行 1127A（使用者在群組要求手動跑盤前/收盤掃描）
- 完整程序以排程 prompt 為準：讀 `~/.hermes/profiles/invest/cron/jobs.json`（cronjob_manage list 會截斷 prompt，jobs.json 才是全文），照 prompt 步驟逐項執行（fini_scan → price_zones → 櫃買個股 `tw_market_flow.py --stock`，上市標缺口 → conditions.json 逐條比對最新 MA5/MA20，偏差>3% 才 patch 更新，報告末行說明）。
- 手動跑完必防重複推播：先 cronjob_manage pause 該排程（要在下次觸發前暫停），再 create 一個一次性 agent 作業（schedule 限當天日期，如 `35 14 7 12 *`）prompt 寫「resume 原作業＋delete 本作業」自我清理；create 的欄位名是 `prompt`，不是 instructions。
- 報告須含：大盤法人＋成交量金額、每檔「公司名+股號」、買進/賣出/失效區（趁跌分批／確認再買兩式）、結尾標「規則化推導非投資建議」。
- cron 腳本入口：`~/.hermes/profiles/invest/scripts/fini_scan.py`（launcher，真身在 skill）

## 來源鏈（每檔主+備）
- 10Y/30Y/實質10Y：Treasury **TextView** HTML 解析（注意：daily-treasury-rates.csv 與 pages/xml 端點已死，回 0B/No results）→ FRED CSV → Yahoo ^TNX/^TYX
- SOFR/EFFR：NY Fed API（注意 refRates/percentRate 格式）→ FRED
- VIX/ETF/BTC/SPX：Yahoo → FRED；DXY：Yahoo DX-Y.NYB → FRED
- CNN fear&greed/廣度：production.dataviz.cnn.io，需 UA+Origin+Referer headers，間歇限流需 retries=2。回傳結構：各指標在 `<key>.data[]`，點為 `{x: 毫秒時間戳, y: 值}`（不是 date/value）；key：fear_and_greed_historical、stock_price_strength(可負，預警B門檻<0)、stock_price_breadth(恆正，看方向)、junk_bond_demand(倍率~1.x)；頂層 fear_and_greed 是現值物件無 data。
- 全部 curl 加 `--doh-url https://1.1.1.1/dns-query`（WSL DNS 間歇失效）、`--http1.1`

## 已知坑
- FRED fredgraph.csv 在本機環境常 >15s 超時，只能當備援不能當主源
- stooq 有 PoW 牆；DBnomics FRED/FRED 404
- 原 finicator 44 張卡僅 11 張有 ≥2 來源，33 張單來源（CNBC/CNN/BLS 各掛各的）
