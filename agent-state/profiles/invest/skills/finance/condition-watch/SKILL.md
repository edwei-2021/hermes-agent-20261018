---
name: condition-watch
description: Use when 盤中/盤後條件式價格・法人・量能信號監控或修改告警門檻。
version: 1.0.0
author: invest-profile
license: MIT
metadata:
  hermes:
    tags: [taiwan-stock, cron, alerts]
    related_skills: [tw-market-flow, risk-alert]
---

# 條件式信號監控（invest profile）

## When to Use
- 使用者要求新增/修改盤中告警條件（價格突破、量能回溫、外資轉買）或詢問为何沒收到/為何收到條件通知。
- 1127A 每日第一份報告刷新 conditions.json 門檻時。

## 架構
- 門檻檔：`scripts/conditions.json`（每條件 id/mode/symbol/board/desc/checks；mode=intraday|postclose）。
- 比對器：`scripts/condition_watch.py`（no_agent cron 直接跑，stdout 非空才推播；有觸發才輸出）。
- 去重：`macro/condition_seen.json`（條件 id+日期，每條件每日告警一次；資料未到位不告警也不記錄，下次重試）。
- 排程：`condition-watch` 盤中 `0,30 9-13 * * 1-5`（腳本內再 gate 9:00-13:35）；`condition-postclose` `0,30 18-19 * * 1-5`（gate 17:45-20:00）。時區 Asia/Taipei。

## 盤中高頻快照推播（「每 N 分鐘回報到某時刻」類需求）
- **交易類警報必須在響起當下可執行（執行時段閘門，先於一切信號設計）**：推播前檢查「使用者收到通知的時刻，該標的是否仍可下單、且當日內仍留有獲利回補時間窗」。信訊號時段與可執行時段錯位＝警報變噪音：例上櫃股(TPEx)放空僅下午盤可下單，盤中高點回落類信號多發生在上午，響起時跌段已走完、13:00 後只剩 30 分鐘回補窗 → 對放空當沖根本不可執行，這種監控不得交付。輪詢頻率不可粗於信號速度（每小時排程抓不到盤中反轉，會落在兩次輪詢之間）。設計前先確認標的的可交易時段＋回補窗；不可行就直接告知使用者無法照-request做，勿硬建。使用者否決某監控方案時全拆（cron+腳本+狀態檔），記憶記「勿重建」，勿自行重建。
- 可跑範例：profile `scripts/stock_track.py`（**多檔**盤中快照追蹤器：股票清單讀 `macro/track_config.json`＝`{"stocks":[{code,name,yahoo,ex(tse|otc),buy_zone,confirm(可null),sell_zone,news_zh,news_en}]}`——換股/加減檔只改這個 JSON，腳本與 cron 不用動；內容：現值/日高低/買賣一/量能节奏/MA20/大盤 ^TWII/條件狀態/國內外新增新聞去重）。推播語意：任一檔觸發即推**整則含全部檔快照**；去重/狀態檔＝`macro/track_seen_multi.json`、`track_push_state_multi.json`（state 逐檔存 last_price/cond，頂層 `_ts`）。固定股舊版 realtek_* 腳本與狀態檔保留為歷史。
- **即時價源用證交所 MIS JSON，不用 Yahoo**：Yahoo 對 .TW 有固定 15–20 分鐘授權延遲（無法調），使用者會抱怨「落差太大」。MIS（證交所自價量站背後端點，即時差幾秒）：
  `https://mis.twse.com.tw/stock/api/getStockInfo.jsp?ex_ch=tse_<code>.tw&json=1&delay=0`，**必要 Referer 標頭** `https://mis.twse.com.tw/stock/fibest.jsp`。回傳 `msgArray[0]`：`y`昨收 `o`開 `h`/`l`日高低 `z`最新價（為 `"-"` 時退回 `trade.z` 最近成交——上櫃 otc 盤中也常見 `z="-"`，退回是必須的不是只在休市）`v`成交量(張，×1000=股) `b`/`a`買賣一(底線分隔字串，split('_')[0]) `t`最新時間HHMMSS。上市 `tse_<code>.tw`、上櫃同端點 `otc_<code>.tw`（欄位全同，v 亦張）；**ex_ch 逗號串多檔實測回空 msgArray——多檔必須逐檔 curl**（每分鐘×N 檔沒問題）。指數 ex_ch 碼不穩，大盤仍走 Yahoo ^TWII。MIS 掛掉才退回 Yahoo 並在訊息標註「Yahoo(延遲15-20分)」讓使用者辨識。
- **變動觸發推播（避免高頻洗版）**：排程 `*/2`（可縮至 `*/1`）只當心跳器，推不推由腳本閘門決定——比對 state 檔 `macro/<name>_push_state.json`（last_price/last_ts/cond）：價動 ≥0.8%、條件狀態字串改變、或有新新聞 → 推；否則距上次推送 ≥9 分鐘推一次「心跳」；其餘輸出空＝靜默。訊息頭帶觸發原因（較上推+x.x%／狀態 A→B／新訊／心跳）。
- MA20 等日均線要排除今日即時棒：`sum(c2[-21:-1])/20`（Yahoo 日線最後一根是今日 live bar，含進去會把均線拉向現值）。
- 模式：cron `no_agent=true`＋`script` 欄（相對於 profile scripts/；no_agent 下 prompt 會被忽略、script 欄才是執行體，命令塞 prompt 會被拒）；排程用 `*/N 10-13 * * 1-5` 粗窗，**收工時機由腳本自 gate**：截止時間寫在 `macro/<name>_until.txt`（ISO），過期/盤外/週六日輸出空＝靜默。之後要再啟用只改那個檔，不必重建 job。**暫停立即生效**＝把 until 檔寫過去時刻（不用停 cron）。**每日自動武裝（現行常態）**：`scripts/arm_track.py` 把 `track_until.txt` 寫成當日 13:35，由 cron `stock-track-arm`（`30 8 * * 1-5`，no_agent＋deliver local）每個工作日自動執行——使用者已明確要求清單內股票**天天**要有 tick，勿改回一次性。代價＝暫停語意改變：寫 track_until 過去時刻只停**當天**（隔天 08:30 即被覆寫重武）；**多日暫停必須 disable stock-track-arm 這個 cron**，只改 until 檔無效。
- 新聞增量走 Google News RSS（比 cnyes 穩，單一字也可能 0 筆）：國內 `news.google.com/rss/search?q=<urlencoded>%20when:1d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant`、海外 `...&hl=en-US&gl=US&ceid=US:en`；regex 抓 `<title>`、跳過第一筆頻道名、過濾「Google 新聞/Google News」行；與 seen 檔去重、只推新增。
- 快照必自帶資料缺口聲明：個股法人/融資是盤後資料（盤中拿不到當日值），收盤後輪次加註「今晚由 condition-postclose 補發」。

## 分時量能與收盤撮合（盤後復盤／量能存檔）
- **Yahoo .TW 1m 分時棒每天只到 13:24**：13:25–13:30 收盤撮合（竞价）不在分時棒內。正式收盤價須取 MIS `z`（收盤後即定版）或 Yahoo 日線——連續交易最後一根分時棒價 ≠ 正式收盤（撮合會再壓/推價格），回報收盤一律用官方定版值。
- **收盤撮合量用 tick 差精確記錄**：13:25 前最後一筆 tick 與 13:30:20 後第一筆 tick 的 MIS 累計股數差＝撮合量；13:30 後 MIS `z`＝正式收盤價。收盤後輪次寫入 `macro/track_auction_<code>_<date>.csv`（撮合價／撮合量／連續段最後價與時間＋備註欄），並在收盤推播加一行撮合摘要。誤差必標：最後 tick 至 13:25:00 間的連續成交會併入撮合量（每分鐘排程下誤差上限約 1 分鐘的量）。**MIS 收盤定版有延遲**：13:30 後第一波回應（實測 13:30:50）z 可能仍為 "-"、v 尚未計入撮合（增量顯示 0 是假象）——正式收盤與撮合量以收盤後（≥13:35）再抓一次 MIS 為準，撮合增量＝定版 v − 連續段末筆累計；auctionlog 尾端的 0 增量不得當成「撮合零量」結論。無 tick 檔（如追溯舊日）才退回 MIS `v`×1000 − Σ 分時棒 推算並標「推算」。此差值占全日量 10–18% 屬常態；占比異常放大 → 走下方「收盤撮合爆量排查」。
- **算量能佔比的分母用全日官方量**（Yahoo 日線或 MIS），勿用分時棒合計（不完整會灌水所有占比，且需隔天發現後公開更正）。
- **來源單位先交叉驗證再入庫**：新資料源與另一來源比對時，分母必須用**官方全日量（Yahoo 1d／MIS 定版）**，不可用分時棒合計——分時棒缺收盤撮合單筆，合計天生比全日少 10–18%，拿它對比會把正常值誤判成「源膨脹」而錯改單位、甚至向使用者發錯勘誤（實測踩過：MIS `v`×1000 與 Yahoo 5m 合計差 ~13% 正是撮合缺口，非單位錯）。MIS `v` 單位＝張＝千股（1張=1,000股，換算只做一次：張×1000＝股，勿再二次換算把 3,136 張唸成 31,360 張）；正確驗證＝MIS `v`×1000 對 Yahoo 1d 全日量，差應在 ±5% 內（延遲差）。確認單位與口徑後才寫進推播與存檔。
- **逐分鐘量能存檔**：`scripts/stock_minutes.py`（cron `stock-minutes`，`40 13 * * 1-5`，no_agent＋deliver local，stdout 空＝不推播；股票讀 track_config.json）抓 Yahoo `range=5d&interval=1m` 按日寫 `macro/track_minutes_<code>_<date>.csv`（time/OHLC/volume，一次回填 5 個交易日）。Yahoo 1m 盤中延遲 15–20 分但收盤後可取完整當日曲線，盤後存檔不受阻。
- **盤中 tick 存檔**：追蹤腳本每輪把 MIS 現價/累計股數/買賣一附寫 `macro/track_ticks_<code>_<date>.csv`（逐檔、不推播）；累計值相減即得各時段量能，與 1m 曲線互為對照。使用者要求「間隔儘量縮短」時排程改 `*/1`（cron 最小粒度），推播閘門設計不變不會洗版；存檔間隔=排程間隔。
- **tick 缺檔診斷**：使用者問「為什麼沒有 tick 檔」→ 先 `cat macro/track_until.txt` 查是否過期（過期＝整輪靜音不存 tick，與腳本/股票清單無關）。**tick 缺 ≠ 分時缺**：track_minutes 由 stock-minutes 13:40 job 獨立產出、不受 until 閘控——盤後復盤優先直接解析自家 `track_minutes_<code>_<date>.csv`（1 分鐘棒），優於回抓 Yahoo 5m 棒。
- **分時量價復盤交付（自 track_minutes CSV，stdlib csv 即可）**：標準五件套＝①逐小時量占比＋區間價路徑 ②VWAP（Σ收盤×量÷Σ量）與收盤對 VWAP 偏離 ③爆量分鐘 Top ④價位帶分布（每 10 元帶量占比，指認主成本帶、收盤是否跌破帶下緣）⑤13:00 後逐 2 分鐘收盤路徑。口徑紀律：CSV 每檔缺 ~10–15% 分鐘列（抓取失敗）→ 只用來講**結構與占比**，全日量一律另取官方全日量並標口徑；開盤首根含開盤撮合（其量占跳高＝開盤大量換手/出貨訊號，與前日同段對比講）。
- **收盤撮合爆量排查（依序）**：1) 先查該日是否為指數調整生效日——MSCI 季調「all changes implemented as of the close of the effective date」，被動基金必須在收盤撮合一次調倉（生效日見 MSCI 公告 ir.msci.com／app2.msci.com 季調 PDF）；注意即使個股不在增剔除名單，權重被稀釋的成分股（如權重大增的權值股排擠其他持股）也會被機械性帶賣，特徵＝量爆但撮合價只小幅偏離連續段尾價。2) 查當日大額成交（協商）公告。3) 連漲段後的法人獲利調節為並列假設。結論一律等 18:00 後法人買賣超到數檢核：排一次性 cron（`schedule='YYYY-MM-DDT19:20:00+08:00'` ISO 單一觸發、`catch_up=true` 關機補跑、deliver origin、prompt 自含全部背景＋自訂判定門檻並標註非投資建議，例：外資賣超≥2,000 張＝與被動調倉吻合度高、<500 張＝大額成交/避單待查；資料未到數就明說，不编數）。**使用者中途提前要求檢核時：先 remove 那個一次性 cron 再手跑分析，否則幾分鐘後重複推播同一件事。**
- **檢核交付階段解讀紀律**：法人買賣超是「全日淨額、不含成交時段」→ 撮合參與者身分公開資料無法證明，報告必寫此死角；法人淨賣量 < 撮合量時不得歸因單一方。外資淨買不排斥「被動賣＋主動買更大」重疊，不得據淨額宣布被動假設成立與否；判定與預設假設相反時直接宣布「不成立」並改列新賣方線索（例：投信連賣＋單日最重＋賣向占比高＝獲利調節形態），勿圓故事。大額成交（協商）明細無可抓公開端點，作為資料缺口寫進報告。收尾必附次日驗證規則（助理自訂門檻寫進報告）：量能回正常＋收盤回到連續段尾價之上＝一次性調檔結案；續爆量＋跌破當日低點＝改判法人賣壓未結束，用連賣日數延續觀察。上市個股當日法人日報抓法與死路端點清單見 tw-market-flow「當日法人日報：Yahoo 法人頁 curl 直接解析」條。
- **撮合機制與現場留檔**：收盤競價 13:25–13:30 只收委託不撮合——該段成交為 0 筆是機制不是資料缺口；全日撮合＝13:30:00 的「一筆」成交（MIS `t` 收盤後恆為 13:30:00），不存在撮合逐筆紀錄。交易所撮合期間每 ~15 秒揭露模擬成交價/成交張數/最佳5檔 → 現場存檔：`scripts/stock_auction_log.py`（cron `24 13 * * 1-5`，no_agent＋deliver local，股票讀 track_config.json、每輪逐檔各存一筆）每 15 秒存 MIS 原始 JSON 至 13:31，寫 `macro/track_auctionlog_<date>.jsonl`（每行含 code）；日後「那 5 分鐘誰掛單、賣單怎麼堆、價格怎麼滑」由此還原。使用者要「撮合成交時序」時的交付格式：收盤前 N 分鐘逐分鐘價量表（存檔 1m 棒）＋13:25–13:30 標 0 成交（機制）＋13:30:00 單筆（官方全日量−13:24 前累計，標「推算」給區間，並註 13:24:59→13:25:00 尾段無法拆出）；撮合單筆與同場最大分鐘量做倍數對照。
- **撮合歸因檢核工具箱**（公開資料能收斂到「法人散戶/放空vs調節」層級，到不了單一公司，死角照實寫）：
  1. 買方算術：Yahoo 法人頁「法人買賣總覽」表的買進/賣出是各法人別**毛額**（張）；散戶毛額買進殘值＝官方全日量−三大法人毛額買進合計。殘值 < 撮合量 → 撮合買盤過半必為法人（算術式收斂，非觀點）。
  2. 放空/當沖假設檢核（資券）：browser 開 `https://tw.stock.yahoo.com/quote/<code>.TW/margin`（資券頁是 `/margin`，法人頁才是 `/institutional-trading`，`/margin-trading` 404 勿試），表頭即有融券增減/余額，點「借券賣出餘額」tab 看借券賣出增減/余額。規則：融券余額僅百張內、單日融券增加歷史峰值僅幾十張 → 散戶當沖千張級放空排除；借券賣出余額才是法人放空通道——以該股單日淨增歷史峰值為基線，比次日到數的當日增減：淨增≈撮合量→放空成立；淨減≥1,000張→空頭回補；變動小於基線峰值→兩者皆排除＝持股者調節。資券當日數據傍晚～20–21 點才到，不到數就排 ~21:30 ISO 一次性 cron 檢核，門檻標助理自訂。
  3. 歸因前先查同日正式大盤背景（Yahoo 指數 widget：漲跌%、成交金額、法人方向）：大盤大漲＋外資回補而個股收盤遭倒、落後大盤數百分比 → 比較像特定持股者出場而非市場性放空（標假設）；新聞標題的外資金額須待当晚官方數確認才可引用。

## 盤後單日個股彙報結構（「分析今天台股狀況」類需求）
大盤（指數漲跌＋證交所成交量/金額＋三大法人億元＋櫃買張數，全部走 tw_market_flow.py 現成輸出）→ 逐檔（MIS 定版收盤±%／日高低與觸及時段／全日張數較昨與 5 日均量比／撮合增量及占全日量%／法人四項淨額＋連買連賣）→ 自訂規則區狀態逐檔列舉並標註「助理自訂門檻、非投資建議」。個股當日/近日量與價的對照基準可直接查 1201A（bars 近日、ghbt 長史，見 market-data-db）。只報可檢核數值，動量型態描述（開高走低/尾盘拉收）須由分時檔的高/低點時間支撐。

## check 型別
- `price`：目前實作走 Yahoo 1d/5m（上市 .TW／上櫃 .TWO，看 board）——注意此價延遲 15–20 分；對延遲敏感的觸發改走 MIS 即時端點（見上節，上市＋上櫃皆可）。
- `close`：Yahoo 5d/1d 最後收盤。
- `vol_pace`：盤中累計量÷時間比例÷20日均量（量能回溫 proxy）；開盤 <15% 時段回傳 None 跳過。
- `foreign_today`：TPEx 個股當日外資買賣超，跑 `tw_market_flow.py --stock CODE --quiet` 後讀 `macro/tw_flow.json`，僅当 dates[-1]==today 才有效。
- `foreign_net_today`／`tuit_net_today`／`dealer_net_today`／`inst_net_today`（單位張，可正可負）：**上市＋上櫃通用**——Yahoo 法人頁 `tw.stock.yahoo.com/quote/<code>.TW|TWO/institutional-trading` 是**伺服器端渲染，curl 直接解析（免瀏覽器）**：抓 HTML→按 `<li class="List(n)">` 切 row→取 `<span>` 序列 `[名稱,買進,賣出,淨額,連N買(累計)]`（千分位逗號要摘掉）＋剝 tag 後 regex `資料時間[：:]\s*(\d{4})[-/](\d{2})[-/](\d{2})`，資料日期≠今日一律回 None（不告警不記錄）。op 支援 >=、>、<=、<（腳本已補 `<=`）。到數時間實測 ~15 點前已可用（比 TPEx 官方 18:30 還早）。**盤後報告直接呼叫 `yahoo_inst(c)` 時**：參數是 condition config dict（`{"symbol":"2379"}`，上櫃加 `"board":"two"`），不是 (code, type)——回傳 `(資料日期, {外資/投信/自營商/三大法人: {buy,sell,net(張),streak}})`；streak 為字串，'賣→買 (淨額)'＝今日反向往非連續日數。呼叫前先讀簽名，別靠猜。連買連賣斷串若為「買→賣 (淨額)」＝今日反向往，非連續日數；要連續歷史就解析同頁「法人逐日買賣超」表：剝 tag 後找「逐日」錨，regex `(\d{4}/\d{2}/\d{2})` 後接 4 個淨額＋持股比率%＋漲跌%＋量——**該表偶發列位移髒值（量與漲跌明顯不匹配），引用前與另一來源核對，過不了核對的列直接跳過不引**。

## 限制（必須對使用者誠實）
- 個股「當日法人買超」只在盤後到數（盤中無法即時取得）；外資/投信條件一律 postclose mode。個股當日法人日報抓法：優先 `yahoo_inst()`（Yahoo 法人頁 curl 伺服器端渲染解析，上市上櫃通用，見上節 foreign_net_today）；官方 T86/exchangeReport 等端點 404 或 DNS 掛（已試死路）；blave/nstock/tradingnote 快取常滯後 2-6 天。

## 維護
- 門檻每日由 1127A 第一份報告刷新（prompt 步驟 2c：與最新 MA5/MA20/低點偏差>3% 就 patch）。
- 修改 conditions.json 後用暫存檔測 main()（monkeypatch cw.COND/cw.SEEN，`--mode=intraday --force`）驗證觸發與去重，勿動正式 seen 檔。
- Yahoo chart API 的 `indicators.quote` 是 list（取 [0]）。
- Yahoo 5m chart 偶發回傳缺 `close` 鍵的 quote dict（限流/空回應）→ 直接 `q["close"]` 會 KeyError 掛掉整輪 no_agent job：一律 `q.get("close") or []` 並退回 `meta.regularMarketPrice`；且 main 迴圈對每條件的 check_one 求值包 try/except（單檔資料源異常跳過該條件，不讓其他股票告警一起死）。實測踩坑：2026-12-02 09:00 整輪 condition-watch 因單檔異常報 error。
