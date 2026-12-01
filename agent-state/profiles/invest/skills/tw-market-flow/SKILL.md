---
name: tw-market-flow
description: 抓取台股大盤與個股成交及三大法人買賣超(TWSE+TPEx)。Use when 報告需外資/投信/自營商資金流。
---

# 台股成交與法人資金流向（tw-market-flow）

腳本：`~/.hermes/profiles/invest/skills/finance/tw-market-flow/tw_market_flow.py`

## 用法
- `python3 tw_market_flow.py` → 全市場統計文字 + 覆寫 `~/.hermes/profiles/invest/macro/tw_flow.json`（fini_scan 讀它產 macro HTML 卡片）
- `python3 tw_market_flow.py --quiet` → 只更新 tw_flow.json
- `python3 tw_market_flow.py --stock 3324` → 個股法人買賣超(張)+成交量/金額統計
- 回補控制：`build_history(mi_cap=N, tpex_cap=M)`；預設 12/12，長回補另行傳參並用 background 跑

## 資料來源（全部官方/公開，已實測）
1. TWSE 三大法人買賣超(億元,大盤,1年每日)：`https://www.twse.com.tw/rwd/IIH/market/foreign?start=YYYYMMDD&end=YYYYMMDD`
   - JSON：`d["foreign"]`＝`{categories:["YYYY/MM/DD"...], series:[{name:外資|投信|自營商|總買賣超, data:[float...]}]}`（值是純 float 不是 {y}；單位億元，可回看約1年）
2. TWSE 大盤成交量/金額(每日)：`https://www.twse.com.tw/exchangeReport/MI_INDEX?response=json&date=YYYYMMDD&type=ALLBUT0999` → 表「大盤統計資訊」列「證券合計(1+6+14+15)」：col1 金額(元)、col2 股數(股)
3. TPEx 三大法人買賣超股數(每日,個股級全表)：`https://www.tpex.org.tw/web/stock/3insti/daily_trade/3itrade_hedge_result.php?l=zh-tw&o=htm&se=EW&t=D&d=民國日期(115/11/25)&s=0`
   - **必須用 curl_cffi (impersonate=chrome124)** 過 Cloudflare；curl 一律 403/challenge。已 `python3 -m pip install curl_cffi` 入 venv。
   - 列 cells：[0]代號 [1]名稱；淨值欄 index 10=外資及陸資、13=投信、22=自營商、23=三大合計（單位股數，/1000=張）
   - 每日全表存 `macro/tpex_stock/<date>.json`，個股歷史由快取累積
4. 個股成交量/金額：FinMind `TaiwanStockPrice&data_id=<code>`（免token，TWSE+TPEx 皆可）

## 已知缺口（要老實標示，勿估算）
- 櫃買(TPEx) 大盤成交「金額」無可抓官方端點（新站全是 JS/舊站 404、CF 擋）→ 大盤金額以證交所計，報告需註記
- TWSE 上市個股法人買賣超「金額」：舊 `zh/api/trade/dailyInvest`、`exchangeReport/t86` 皆 404，暫無官方可抓端點（TPEx 個股有）→ 上市個股金額只能大盤級
- 上市個股法人「張數」二手補充：`https://toalpha.tw/stock/<code>` 頁面含每日收盤＋外資/投信/自營商張數表（web_search 摘要或 web_extract 取）。屬二手整理非一手官方，引用時須標來源；官方端點恢復可抓時以官方為準
- **當日（今日）法人日報：Yahoo 法人頁 curl 直接解析即可（上市上櫃通用）**：`https://tw.stock.yahoo.com/quote/<code>.TW|TWO/institutional-trading` 是伺服器端渲染，curl 抓 HTML 就能拿到當日值——關鍵是讀頁面「資料時間」欄判到沒到今日（≠今日回 None，勿用舊值充當日），不必 browser。解析法與 check 型別見 condition-watch「foreign_net_today」條（profile `condition_watch.py` 的 `yahoo_inst()` 可直接 import）。toalpha/nstock/blave/tradingnote 的靜態快取同樣滯後數日，「當日法人數」勿用。
- 個股法人日報的官方舊端點已全部死路勿再試：`exchangeReport/T86?response=json`、`zh/api/trade/STOCK_D`、`data/mi/v3/MI_00xx`、`webquery.twse.com.tw`（解析不到）、wantgoo 404。引用 Yahoo 法人頁數值時標「源於證交所三大法人日報，經 Yahoo 轉貼」
- 法人數據公告時間：官方約收盤後 18:00，但 Yahoo 法人頁實測可早至 ~15:00 到數（以頁面資料時間為準）；早上排程拿到的必是前一交易日

## 輸出格式（沿用使用者定案）
客觀 stat_line：現值｜距3月均值｜距1月前｜區間｜X/N 日高於現值；法人另加近5日/20日累計。不加綜合分數。個股法人以「張」呈現並附紀錄日數。
- 區間標籤必須匹配實際歷史長度：歷史 <120 筆時寫「近N交易市區間」、日數寫「X/N 日高於現值」，禁用「1年區間/近一年」字樣——使用者只要可檢核事實，標籤誇大歷史長度即失credibility。
- 累計線附歷史起日（如「自 2026-08-20 起累積」），缺項（如櫃買金額）在文字內自帶「缺項，未估算」說明。

## 注意
- 使用者轉述的價格／數量與官方資料不符時（常見：連續段尾價誤當收盤、看錯欄位），先用 MIS／官方日線核對實際值，溫和指正後再就「現象本身」分析；不要在錯誤數字上建分析。
- 盤中個股即時報價（非法人資料）走證交所 MIS：`mis.twse.com.tw/stock/api/getStockInfo.jsp?ex_ch=tse_<code>.tw&json=1&delay=0`＋Referer `fibest.jsp`；`v`＝成交張數(×1000=股)，收盤後 `z`＝正式收盤。細節與分時棒缺口（Yahoo 1m 每天止於 13:24、收盤撮合不在內）見 condition-watch「盤中高頻快照／分時量能與收盤撮合」節。已實測不可用的替代探路：`stockq.twse.com.tw`、`twse-webquery.twse.com.tw`、`/zh/api/trade/STOCK_M`、`MI_4100/api/getQuoteData`、GoodInfo 正則——勿再重試；Yahoo .TW 延遲 15–20 分。
- 所有 TWSE HTTP 走 `--doh-url https://1.1.1.1/dns-query --http1.1`（WSL DNS 間歇失效）
- 歷史檔：`macro/tw_flow_hist.json`(TWSE)、`macro/tw_tpex_hist.json`(TPEx)、`macro/tw_stock_hist.json`(個股)，逐筆持久化可中斷續跑
- curl_cffi 遺失時 TPEx 項自動缺項（graceful）
- FinMind 個股欄位為 `Trading_Volume`/`Trading_money`（不是 volume/trade_amount）；--stock 模式跳過回補免卡 DNS
- 每 run 回補上限 mi_cap=12/tpex_cap=12（TPEx 每日全表 ~940KB，回補 25 筆會超 terminal 420s 上限）；長回補用 background+notify
- 輸出 pip 給 tail 時 python 會緩衝丟失，除錯用 `python3 -u`
