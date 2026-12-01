# 個股資料端點速查（皆實測）

## 價格
| 用途 | 端點 | 備註 |
|---|---|---|
| 台股當日/即時 OHLC | `query2.finance.yahoo.com/v8/finance/chart/<code>.TW`（上市）/ `<code>.TWO`（上櫃） | range=10d interval=1d；盤中 5m K 用 interval=5m；收盤後 Yahoo 即日收盤定版 |
| 大盤指數 | Yahoo `^TWII` | 加權日收 |
| 1年+歷史 | FinMind `api.finmindtrade.com/api/v4/data?dataset=TaiwanStockPrice&data_id=<code>` 免 token（欄位 close/Trading_Volume/Trading_money；當日列傍晚才有）；美股用 Yahoo chart range=1y | |

## 法人 / 成交 / 籌碼
- 大盤與 TPEx 個股：tw-market-flow skill（官方端點）
- 上市個股法人張數（二手）：`toalpha.tw/stock/<code>`；券商目標價：`toalpha.tw/stock/<code>/brokers`（含報告日期、評等、來源媒體）
- 每日三大法人張數表＋融資/融券餘額（收盤後約 15:30 更新）：`tradingnote.tw/dashboard/<code>?interval=1d&isMarketDefault=true`（web_extract 直接可讀，含近 5 日表與 5 日合計）
- 三大法人 5/20 日合計、連 N 日買超天數：`signova.tw/stock/<code>`
- 籌碼集中度／外資持股比（週頻）：`histock.tw/stock/<code>`
- 集保大戶/散戶持股比、股東人數週序列：`toalpha.tw/stock/<code>/holders`
- 個股當日法人數只能盤後約 18:00 後取得；盤中追蹤只能報價量＋新聞，缺口要寫明。
- **口徑陷阱**：各站「大戶」門檻不同（集保 100 張／400 張／千張），同一檔大戶持股比可差 10+ 個百分點——引用時必標門檻與站名，数字不一致≠資料錯。

## 估值 / 分析師
- investing.com 摘要：平均目標價、分析師人數 Buy/Sell
- cnyes「速報 - Factset 最新調查」：中位/最高/最低目標價與調幅
- ToAlpha 股票頁：本益比/PBR/殖利率/市值/52週高低

## 新聞
- `cnyes_search.py <公司名> --days N --limit N`（API 間歇回 0 筆 ≠ 無新聞，轉 web_search）
- Google News RSS（risk_scan.py 內建模式）

## 法律文件
- 聯邦法院命令/起訴書 PDF：`govinfo.gov/content/pkg/USCOURTS-<district>-<docket>/...`；`law.justia.com/cases/...`
- SEC：`sec.gov/Archives/edgar/...` 424B4（IPO 價）、F-6（ADR 比例）
- 律師事務所 case 頁：階級定義與起訴摘要
- DOJ 歷史案件：justice.gov/archive/opa/pr/

## curl 模板
`curl -sS --doh-url https://1.1.1.1/dns-query -m 20 -A "Mozilla/5.0" "<url>"`
