---
name: stocks
description: Stock quotes, history, search, compare, crypto via Yahoo.
version: 0.1.0
author: Mibay (Mibayy), Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Stocks, Finance, Market, Crypto, Investing]
    category: finance
    related_skills: [dcf-model, comps-analysis, lbo-model]
---

# Stocks Skill

Read-only market data via Yahoo Finance. Five commands: `quote`, `search`,
`history`, `compare`, `crypto`. Python stdlib only — no API key, no pip
installs. Yahoo's endpoint is unofficial and may rate-limit or change.

## When to Use

- User asks for a current stock price (AAPL, TSLA, MSFT, ...)
- User wants to look up a ticker by company name
- User wants OHLCV history or performance over a date range
- User wants to compare several tickers side by side
- User asks for a crypto price (BTC, ETH, SOL, ...)

## Prerequisites

Python 3.8+ stdlib only. Optional: set `ALPHA_VANTAGE_KEY` to enrich
`market_cap`, `pe_ratio`, and 52-week levels when Yahoo's crumb-protected
fields come back null. Free key: https://www.alphavantage.co/support/#api-key

## How to Run

Invoke through the `terminal` tool. Once installed:

```
SCRIPT=~/.hermes/skills/finance/stocks/scripts/stocks_client.py
python $SCRIPT quote AAPL
```

All output is JSON on stdout — pipe through `jq` if you want to slice it.

## Quick Reference

```
python $SCRIPT quote AAPL
python $SCRIPT quote AAPL MSFT GOOGL TSLA
python $SCRIPT search "Tesla"
python $SCRIPT history NVDA --range 6mo
python $SCRIPT compare AAPL MSFT GOOGL
python $SCRIPT crypto BTC ETH SOL
```

## Commands

### `quote SYMBOL [SYMBOL2 ...]`

Current price, change, change%, volume, 52-week high/low.

### `search QUERY`

Find tickers by company name. Returns top 5: symbol, name, exchange, type.

### `history SYMBOL [--range RANGE]`

Daily OHLCV plus stats (min, max, avg, total return %). Ranges: `1mo`,
`3mo`, `6mo`, `1y`, `5y`. Default: `1mo`.

### `compare SYMBOL1 SYMBOL2 [...]`

Side-by-side: price, change%, 52-week performance.

### `crypto SYMBOL [SYMBOL2 ...]`

Crypto prices. Pass `BTC` (the script appends `-USD` automatically).

## 投資分析產出規範（使用者硬性要求，每次個股分析都適用）

每個論點必須分成三類並明確標註，不得混雜：
1. **【資料】** — 可驗證的公開數據（財報、營收、行情），每條附可點選的 URL（Markdown link，方便查核）。自行計算的衍生值（本益比、市值等）要寫明「我依公開數字計算」並給輸入值來源。
2. **【分析師建議】** — 法人/分析師評等與目標價，一律附轉述媒體的 URL，並標註是否具名（未經具名的投顧轉述本身就是可信度限制）。先查上方彙整來源（toalpha、FactSet 速報）再逐條核對。另以現值換算 PER 等衍生值放【資料】並標明「我依公開數字計算」。
3. **【我的意見】** — 自己綜合的判斷，整段圈禁在標註區、明示無外部來源，讓使用者可以整段忽略而不損失事實。

未附來源不得給出影響投資決策的「意見」。結尾附免責與時效提醒（大環境新聞可能在分析期間更新，引用連結以最新為準）。

## Pitfalls

- Yahoo Finance's API is unofficial. Endpoints can change or rate-limit
  without notice — if requests start failing, that's why.
- 台股 Yahoo 代碼：上市 `1234.TW`、上櫃 `1234.TWO`（上櫃如 3324 雙鴻用 .TW 會回 Not Found，別據此斷定 Yahoo 無此股）。先查市場別（櫃買中心新聞/法說報導提到「上櫃」「櫃買」即 .TWO），某後綴回空時必試另一個；`search` 查中文名常無結果，直接試代碼。
- **Yahoo 對 .TW/.TWO 盤中報價有固定 15–20 分鐘授權延遲（無法調），盤後才定版**：盤中「現值」需求不可用本技能充當即時源，改走證交所 MIS 即時 JSON（端點與欄位見 condition-watch「盤中高頻快照」節）；引用 Yahoo 盤中價時須標註延遲。1 分鐘 K 棒每天止於 13:24，收盤撮合（13:25–13:30）不在分時內，正式收盤價以日線/MIS 為準。
- 台股基本面缺口用姊妹技能補：月營收用 `tw-monthly-revenue`（FinMind API），財經新聞與法人報導用 `cnyes-news-search`（searchAllMatch 端點；法人報告多半只經媒體轉述，引用時附文章 URL）。
- Yahoo 回空時的台股日價備援：FinMind `dataset=TaiwanStockPrice&data_id=<代號>&start_date=...`（免 token），欄位 open/max/min/close/Trading_Volume（張×1000=股），可直接算 1年高低、距高%、近N月報酬、MA50/200、近一年高於現值日數。注意偶有異常低量日（幾百張 vs 數千張均量），屬資料源缺漏——價格需與新聞交叉核實，勿單獨引用該日量能。
- 券商目標價/評等彙整來源（個股蒐集必查）：`toalpha.tw/stock/<代號>/brokers`（逐家評等、目標價、日期、出處、距現價%）；鉅亨網「FactSet 最新調查」速報給分析師人數、目標價中位數變動史與 EPS 預估表（cnyes 搜 `FactSet <公司名>`）。引用時逐條附 URL。
- 要建多年/多週期歷史檔庫或回測資料（分鐘 K 每日累計、期貨日線、SQLite）→ 用姊妹技能 `market-data-db`，本技能僅供單次查詢。
- 本檔路徑依 profile 而定；invest profile 下腳本在 `~/.hermes/profiles/invest/skills/finance/stocks/scripts/stocks_client.py`，先確認實際位置再執行。
- `market_cap` and `pe_ratio` may return null on `quote` when Yahoo's
  crumb session isn't established. Set `ALPHA_VANTAGE_KEY` to backfill.
- Add a small delay between bulk requests to avoid rate-limiting.
- This is read-only — no order placement, no account integration.

## Verification

```
python ~/.hermes/skills/finance/stocks/scripts/stocks_client.py quote AAPL
```

Returns a JSON object with `symbol: "AAPL"` and a numeric `price` field.
