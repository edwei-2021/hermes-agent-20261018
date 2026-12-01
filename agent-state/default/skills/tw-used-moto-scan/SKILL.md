---
name: tw-used-moto-scan
description: "Use when scanning Taiwan used-bike listings anonymously."
---

# Taiwan used motorcycle listing scan (no login needed)

## Sources that work anonymously
1. FB Marketplace search (real browser only, web_extract fails on item/search pages):
   - `https://www.facebook.com/marketplace/taipei/search/?query=<model>` (also try taichung, kaohsiung)
   - Scroll to bottom 3-4x (1.5s apart) to load cards; extract `a[href*="/marketplace/item/"]` innerText + href.
   - Item pages (`/marketplace/item/<id>/`) open anonymously in browser; `document.body.innerText` contains seller description with 年份/里程/售價/地點. ~3s wait per page; batch 6-8 pages per browser_exec call.
   - Append each page's raw innerText to a scratch .jsonl as you go (survives timeouts), and print only a compact digest per page: regex `Seller's description(.{0,700})` for the description, `Listed…in <loc>` for location, `NT$[\d,]+` for price. The item title sits between the "Toys & Games" category nav and the price — if a digest misses it, recover it later from the saved jsonl.
2. Webike 摩托車市 (has 里程 column; model IDs are NOT guessable — find via web_search `"<model> site:moto.webike.tw"` or the brand page links). web_extract often returns http_error here — go straight to browser if it fails:
   - MT-07: `https://moto.webike.tw/brand/YAMAHA/motor/2417`
   - MT-10: `https://moto.webike.tw/brand/YAMAHA/motor/5329`
   - MT-03: `https://moto.webike.tw/brand/YAMAHA/motor/4396`（主力 548 件）+ `.../motor/1622`（舊式 36 件）
   - S1000R: `.../motor/2398`（26 件，真 S1000R）。警告：`.../motor/2060` 是 S1000RR（K46 跑車）不是 S1000R（skill 舊版標錯，2026-10-31 發現），且 2060 內文偶有誤標「S1000R」者，一律按 RR 排除
   - S1000XR: `https://moto.webike.tw/brand/BMW/motor/5006`（9 件；含新車預購＋失效舊掛，實際可售常僅 4-5 台，每日全收即可）
   - 品牌頁抓 model id 法：curl /brand/YAMAHA|BMW 後 regex `motor/(\d+)" title="【[^】]+】<MODEL>`（同型號多 id＝年式/小改分頁，用「目前物件：(N)」挑有量的）
   - Sort by price: append `?order=price`. Listings repeat heavily (same dealer cross-posts variants) — dedupe by year+km+price.
   - Listing rows render in innerText below the marker 目前物件 as blocks (車行 / 【brand】model / 縣市 區 / 售價 / 出廠 / 里程); scroll to bottom first. The 中古車 sidebar filter click is unreliable — don't fight it; the price-sorted page already surfaces the cheap used units, just skip 售價：電洽 entries (mostly 新車 dealer bait).
3. Market medians / transaction ground truth: `https://moto.carbook.tw/bikes/<brand>-<model>` (e.g. yamaha-mt-07; web_extract works) — per-year medians, km-band medians, seller-type split, and the key negotiation number: 近30日下架前開價中位 (delist ≈ sold, usually far below the on-sale median — price against THIS, not asking prices). `https://motoindex.tw/bike/mt-07/` also gives per-year medians; its /listings/ page is JS-rendered and empty to web_extract.

## Categories (Ed's standing rules, 2026-10)
- MT-07 ≤20萬 / MT-10 ≤25萬, km ≤40k — top 5 competitive.
- MT-07 year ≥2023 (added 2026-10-28): no price/km cap; cheapest 5, tie-break by lower km. Dealer 預售 listings count but must be labelled 預售. Store in purchase-compare.json scans[].mt07_2023plus_top5.
- 2026-10-31 Ed caps for new models: MT-03 ≤10萬、S1000R ≤25萬、S1000XR ≤25萬（皆 km ≤40k）。市場校準基準見 purchase-compare.json market_context 的 mt03/s1000r/s1000xr_market_2026_10_31。翊帆國際「0元交車」全系為貸話術假低價，不入榜。

## Pitfalls
- FB card titles rarely contain the model year — for the 2023+ category run a dedicated search query "MT-07 2023" (cards found this way carry the year in title) and still open pages to read km from description (里程：/里程｜ patterns, values like 9,547 or 16154).
- Opening item pages back-to-back triggers login wall fast. Pace: visit /marketplace/ home 3.5s → item page 6.5s wait; batch ≤6 pages per browser_exec call.
- Evening runs (after ~20:00) wall much harder: batch ≤4 pages, expect half walled anyway — log walled IDs as 待查 with card-level data (card innerText often carries year+price; km only on page) and lean on Webike.
- browser_exec mid-batch death variant "CDP WS handshake failed … remote browser WebSocket connection failed" = daemon died; mkdir -p the exact "workspace" path the error returns (plus ~/.hermes/cache/scratch/agent-browser-h_local), then retry the same call with new_tab — recovers cleanly.
- 2023+ MT-07 market band observed 2026-10: 17.8萬(9.5k km)–25.8萬(623km 保固車); <17萬 2023 listings are usually 預售 or loan pitches.
- Webike MT-07 (motor/2417) had zero 2023+ stock on 2026-10-28 — FB is the primary source for this category.
- browser_exec dies mid-run with "local browser could not be started … _stdout_get No such file": the scratch 24h pruner deleted the browser workspace dir `~/.hermes/cache/scratch/agent-browser-h_*`. Fix: `mkdir -p` the missing dir and retry browser_exec (new_tab); fallback = web_extract on saved item URLs.
- Pass JS to `js()` as a Python raw string (`r"""…"""`) — `\n` inside a JS regex literal becomes a real newline in a normal string and every extraction in the call dies with "Invalid regular expression".
- FB card titles are often empty; must open item pages to identify model/year/km.
- The same physical bike circulates under many FB item IDs (dealer cross-posts) and also on Webike — URL-dedupe alone double-counts; also dedupe within a scan by year+km+price+location.
- Many listings are 車行 with 貸款話術 ("0元交車", "3500入手") — first-month price bait, flag them.
- Titles like "2016 Yamaha mt" are ambiguous (MT-07/10/15/25) — verify in description before counting.
- FB search for "MT-10" fuzzy-returns MT-09/MT-03/MT-15 listings. If the title carries an explicit model token (MT09/MT-09/MT15…), TRUST IT and drop non-target models outright — never log a visible "MT09" title as "MT-10 型號不明/待查" (Ed corrected this on 2026-10-29, FB item 1363911085821707). Only titles with NO model token at all qualify as 型號不明.
- Mileage is seller-declared; always note 里程保證/實車確認 as a check item.
- Do not waste calls on 蝦皮 (login wall), 露天 (JS-rendered, needs login), Yahoo 拍賣 (anti-crawl) — used bikes in Taiwan circulate on FB Marketplace + Webike; skip e-commerce platforms for full bikes.
- When the buyer requires 出售者可信: verify the same bike appears on both FB and Webike with matching year/km/price/location (cross-listing = real seller signal); 個人自售 tag + detailed condition description (一手車/無摔無事故/改裝清單/保養紀錄) beats bare listings; a dealer mass cross-posting the same unit many times is legit inventory, not spam, but price is dealer-inflated.

## Output convention
Rank by competitiveness vs the buyer's stated criteria (price cap, km cap, exceptions), give top 5 with 優/劣 per pick, Traditional Chinese, plain text (no Markdown)——2026-11-03 起交付送 Telegram 群「購買物品及房地產諮詢」(telegram:-5328108646)＋TG Home，取代原 LINE 群組，純文字格式不變。Append raw candidates to ~/.hermes/data/purchase-compare.json under scans[] with date; dedupe against previous scans by URL before presenting. When running a scheduled daily scan early on the user's word, after finishing touch the job's marker `~/.hermes/data/.scan-done-<jobid>-$(date +%F)` so the evening cron run skips instead of duplicating.