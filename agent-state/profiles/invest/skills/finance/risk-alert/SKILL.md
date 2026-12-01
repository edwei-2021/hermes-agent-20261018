---
name: risk-alert
description: Use when 高風險事件(訴訟/調查/撤回財測)須及時推播。盯 watchlist 股票新聞，僅新事件告警。
---

# risk-alert 高風險事件告警

## 元件
- 掃描器: `~/.hermes/profiles/invest/scripts/risk_scan.py`
- 清單: `~/.hermes/profiles/invest/watchlist.json`（`{symbol,name,lang:zh|en}`；使用者要加股票就改這檔）
- 去重檔: `~/.hermes/profiles/invest/macro/risk_seen.json`（保留最近 5000 個標題鍵）
- Cron: `risk-alert`（no_agent，script=risk_scan.py，`10 * * * *` Asia/Taipei，deliver origin）。空 stdout=不推播（watchdog）。

## 資料源
- Google News RSS `q=...+when:2d`（zh: hl=zh-TW/gl=TW；en: hl=en-US）。en 查詢為 `代號 OR "公司名"` —— OTC/ADR 代號（如 HXSCL）新聞覆蓋稀疏，只查代號會漏掉以公司名報導的訴訟/調查；watchlist 的 en name 欄因此要填精確英文公司名（可加引號比對）。
- 中文加碼鉅亨: `api.cnyes.com/media/api/v2/searchAllMatch`，list 在 `d["items"]["data"]`（不是 items 直達 list！）。

## 規則（告警與否的來源=字根表，非判斷）
- `EN_HIGH`/`ZH_HIGH` regex 於 scripts/risk_scan.py：訴訟/class action/investigation/withdraw guidance(含 "Guidance Withdrawn" 反向語序)/going concern/bankruptcy/delist/restatement/內部人賣股；中文: 集體訴訟/起訴/約談/搜索/下市/撤回財測/內線交易 等。
- 降評、目標價下修刻意「不」告警（屬中等風險，留給日報），避免雜訊。

## Pitfalls
- 短字根必須加詞界線：未加 `\b` 的 `sues`/`sued` 曾誤命中 "Pur**sues**"/"I**ssued**"（2026-11-27 實測誤報）。新字根一律 `\b...\b`，改後用既有標題跑命中/不命中各一例驗證。
- cnyes `items` 是分頁 dict，資料在 `items["data"]`。
- 改 regex 後用既有標題跑 `python3 -c "import risk_scan as rs; print(rs.EN_HIGH.search(...))"` 驗證命中/不命中各一。
- 加入新股票流程：先用 web_search 驗證代號身分並取來源（新股/OTC/ADR 的代號與市場易搞錯，如 SPAC 新上市、OTC GDR 比例），改 watchlist 後跑一般掃描（**不要 --baseline，就算一次加好幾檔怕轟動也不可**）——一般 run 會把既存真實高風險事件當新事件輸出且順帶記為已讀，當場轉述給使用者；--baseline 的機制是把回溯窗（5 天）內全部命中無聲寫進 seen，而新上市公司恰好高機率高風險事件（律師事務所 investor alert、IPO 證券訴訟）正在窗內，吞掉的就是使用者剛加的這檔最該知道的事；--baseline 只適用初始建整檔基準，若已誤用，立即補跑一次一般掃描並轉述結果。
- SPAC 合併上市的公司是證券訴訟高發標的，加入後特別留意前幾天有無律師事務所 investor alert。
- watchlist 代號會因再上市/換市場而失效（OTC ADR/GDR → 正式 ADS 上市等）：Yahoo chart 回傳 `result=None`／「may be delisted」即訊號，此时掃描只剩公司名查詢在撐coverage。分析前先驗證「現行可交易代號」並更新 watchlist，否則價格類告警與個股統計都掛在死代號上。
- 訴訟告警分析必比對「訴訟階級定義 vs 持有標的」：起訴書常只涵蓋特定證券（如 IPO ADS 認購者），同一公司的舊 OTC 代號或二級市場買家可能不在階級內——先讀律師事務所頁/法院文件確認 class definition，再回答使用者「這對你的持倉意味什麼」。
- 去重鍵=符號+標題前80字去空白；同標題不同連結視為同一事件。
- Google News 連結是 redirect 長網址，會轉到原始來源，屬正常。
