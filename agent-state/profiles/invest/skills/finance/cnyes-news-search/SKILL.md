---
name: cnyes-news-search
description: Search 鉅亨網 (Cnyes) financial news and headlines. Read-only.
version: 1.0.0
author: invest-profile (local rebuild of browse-sh/cnyes skill)
license: MIT
metadata:
  hermes:
    tags: [finance, news, taiwan, cnyes, zh-tw]
    related_skills: [stocks, tw-monthly-revenue]
---

# 鉅亨網新聞搜尋（Cnyes news search）

## When to Use

- 使用者問某檔股票／公司／宏觀主題（AI、半導體、美債、匯率、加密幣）的台灣財經新聞。
- 需要「今天台股／市場重要新聞」摘要時（--list）。
- 只讀查詢；引用時附文章 URL 與台北時間發布時間；絕不給投資建議。

## 用法

```bash
# 關鍵字搜尋（預設回溯 90 天）
python3 scripts/cnyes_search.py "晶片"
python3 scripts/cnyes_search.py "輝達" --days 30 --limit 10

# 今日重要新聞列表
python3 scripts/cnyes_search.py --list
```

腳本輸出 JSON：`news_id, title, url, published(台北時間), keywords, payment(付費牆 0/1), excerpt`。

## 底層端點（可自行組合）

- 搜尋：`https://api.cnyes.com/media/api/v2/searchAllMatch?q=<urlencoded>&page=N&startAt=M-D-YYYY&endAt=M-D-YYYY`
  - ⚠️ 日期格式是 **M-D-YYYY**（站方自己就这么发），不是 ISO。
  - 回傳 `items.data[]`：`newsId,title,content,keyword[],publishAt(unix),payment`。
  - 這是 all-match／標籤對齊的搜尋：多字詞或太口語的查詢可能 total=0，換更短、更像新聞標籤的詞（例：「晶片」1 筆、「AI」5429 筆）。
  - **連單一公司名（如「瑞昱」）也可能 0 筆**（站內標籤未對齊）——確認市場上明明有新聞仍 0 筆時，改抓 Google News RSS：`news.google.com/rss/search?q=<urlencoded>%20when:1d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant`（海外版 `hl=en-US&gl=US&ceid=US:en`），regex 取 `<title>` 並跳過首筆頻道名與「Google 新聞」行。
- 今日頭條：`https://api.cnyes.com/media/api/v1/newslist/24h`
- 文章全文 URL：`https://news.cnyes.com/news/id/<newsId>`（正文用 web_extract 或 curl 取）

## 注意

- 詞用正體中文命中率最高；腳本不處理簡體→正體轉換，可先手動轉。
- 若本機 DNS 故障（WSL 常見），curl 加 `--doh-url https://1.1.1.1/dns-query`；腳本已內建此 fallback。
- `payment=1` 為付費內容，摘要仅供参考，不可轉載全文。
