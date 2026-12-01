# 591 租屋網 (rent.591.com.tw) scan recipe

Verified 2026-10-29 on Kaohsiung.

## URLs
- List: `https://rent.591.com.tw/list?region=17&section=<id>&page=N` (region 17=高雄; section ids are the SAME 243-282 series as land.591/sale.591 map ids). Monthly-rent filter `&price=<min>_<max>` (元, e.g. `0_22000`) works on the SPA list. Rent-side BFF endpoints (bff-house/bff-rent `/rent/list`) do not serve usable data — collect via browser SPA card scraping, flushing the JSON pool to disk after every page so a timeout never loses collected cards.
- Detail: `https://rent.591.com.tw/<numeric-id>` — NOT the sale-site `rent-detail-XXXX.html` shape; select with `a[href^="https://rent.591.com.tw/"]` filtered by `/\d{6,}/`.
- Section-id discovery for any city: navigate `list?region=<r>&section=<n>` and read `document.title` ("左營區租屋 | ...") — the district nav is a JS dropdown with no plain anchors, so probing titles is the only fast map. Kaohsiung verified: 243新興 244前金 245苓雅 246鹽埕 247鼓山 248旗津 249前鎮 250三民 251楠梓 252小港 253左營 254仁武 255大社 256東沙 257南沙 258岡山 259路竹 260阿蓮 261田寮 262燕巢 263橋頭 264梓官 265彌陀 276內門 277杉林 278甲仙 279桃源 280那瑪夏 281茂林 282茄萣 (266-275 unmapped — probe titles if needed: 林園/大寮/大樹/旗山/美濃 etc.).

## Card extraction
- Cards lazy-load: after load, `window.scrollBy(0,1500)` ×4-5 with ~1.2s gaps before extracting; page 1 yields ~18-37 unique cards.
- Card text is pipe-joined: `仲介標籤|標題|區名-路段|格局|X坪|距{站名}{N}公尺|月租元/月`, plus tag words (有車位/含車位/有電梯/近捷運/可養寵…) and fee notes `(額外費用 N元/月)` / `(租金含車位租金/管理費)` when present. Parse road via `(?:區名)-([^|]+)`, 坪 via `(\d+(?:\.\d+)?)坪`, rent via `([\d,]+)元/月`.
- **Landmark proximity straight from card tags**: the nearest-station tag is `距{站名}{N}公尺` where 站名 is a named POI (三多商圈 / 凱旋二聖 / 輕軌高雄展覽館站…), not always the literal 捷運 — extract with `距(\S{2,12}?)(\d+)公尺`; `距捷運(\d+)` silently misses every named-station card. For 「靠近某商圈/地標」 rental requests, cards tagged `距<地標>` are a ready-made proximity sort — rank by that meter count, no geocoding needed.
- **Parking candidates: filter the card pool first** — search card text for `含車位|有車位|車位另|附.*車位|平車|停車` BEFORE fetching any detail page; agent-stated parking in card/title text is a reliable positive signal, detail pages only then fill fee/type.
- Rural districts (茄萣 etc.) may have only ~3 listings AND a card template missing the 區-路段/坪 fields — treat missing fields as "no comparable", do not fabricate; optionally open detail pages to fill.
- List cards show NO posting date; the DETAIL page does (below).

## Posting-age signal (time-on-market without tracking removals)
Detail page body contains `此房屋在X天前發佈` / `X天前發佈，租到概率高`, plus `瀏覽NNN` and `(N小時內更新)`. Extract with regex on innerText: `[^|]{0,30}(天前發佈|更新)[^|]{0,30}`. One scrape of detail pages therefore yields per-listing days-listed — a snapshot of rental speed. "更新" does NOT reset 發佈 age; but agent pull-and-repost creates a NEW id and resets it (underestimates age). 下架 ≠ 租掉 (may转售/转平台). Ground truth = match listing address+rent±10% against 租賃實價登錄 transactions: 刊登日→成交日 is the hard time-to-rent.

## Parking (車位) determination — trustworthy sources on 591租
Detail HTML (`curl https://rent.591.com.tw/<id>` — SSR ~110KB) carries three parking signals, two of them misleading:
- The amenity icon block (`ic-house …</dt><dd>車位</dd>`) is a GENERIC LEGEND — the same ~14-icon set renders on every page regardless of amenities. Never infer from it.
- The SEO/JSON description array carries a per-listing token `無車位` / `含車位` (or 車位有償/車位免費): `無車位` present = authoritative NO; token ABSENT = unknown, NOT yes (parking listings may carry no token at all). The array item right after `無車位` is the deposit amount — do not mislabel it as parking fee.
- Trustworthy YES = card/title/description explicitly states 有車位/含車位/車位另租/含車位租金 — quote it and read the fee from `(額外費用 N元/月)` or `(租金含車位租金/管理費)`.
- Core commercial-district rentals in low/mid rent tiers rarely include 汽車位. When the exact radius yields (near-)zero parking listings, deliver TIERS instead of padding: A = parking-included listings in a slightly wider ring (each row states its distance to the landmark), B = exact-core listings marked 無車位 (qualitative note on street spaces/paid lots nearby, flagged as unverified), C = parking yes but 坪數/格局 out of spec. Never imply parking from mere absence of 無車位.

## Official rent data
- plvr.land.moi.gov.tw Open Data (same system/format as 買賣實價) includes the 租賃 dataset — reuse the existing download pipeline; published 1st/11th/21st monthly. 月租總額 is accurate; 面積 is registered area (balcony/parking inclusion varies) so per-ping rent is noisy — report 月租總額 as the hard number.
- rpr.land.moi.gov.tw does not resolve from this host — don't try.
- District-level average rent/ping: https://moisagis.moi.gov.tw/rent/ (內政部租金查詢系統, server-rendered).

## Browser quirks hit here
- `js()` expressions containing JS regex with `\n` MUST be Python raw strings (`r"""..."""`) — a plain string turns `\n` into a real newline and the JS silently returns empty.
- `page_info()` returns a dict — `str(pi)[:300]`, not slicing the dict directly.
- Decoding SSR-embedded escaped JSON: NEVER `h.encode().decode('unicode_escape')` on a whole UTF-8 page — it mojibakes every Chinese character and keyword searches then silently return empty. Replace only the escapes: `re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1),16)), h)`.
- Listing ids loaded from JSON pools are strings — index lookup dicts with `int(r['id'])` or dedupe silently KeyErrors/misses everything.

## 「目前刊登出租」套盤全量＋pin 座標＋相似配對（2026-11-16 定案，任務5A 租金參考改版）
- **Ed 指正（11-16）**：租金參考用內政部實登租約＝地址多為路段級，物件↔案例距離必錯；「目前刊登出租」的類似標的類需求一律改用 **591 租屋網目前刊登盤**（每件詳情頁有 pin，距離 pin↔pin 直線，每件附 rent.591 連結可逐筆驗證）。刊登狀態是即時快照，舊池禁沿用（pool_registry 標 POINT_IN_TIME）。
- **列表全量 id 免瀏覽器**：`list?region=&section=&page=N` **帶 page 參數即回 SSR 全頁（~350KB）**，內含 JSON-LD `itemListElement` 全 id；不带 page 的 URL 回 75KB JS shell（curl 拿不到卡片）。臺北市 section 正典：中正1 大同2 中山3 松山4。`&type=1&section=` 之類格局過濾參數無效（回 404/無過濾）。
- **詳情頁 pin 抽取**（`curl rent.591.com.tw/<id>` SSR ~150KB，無 `"latitude"` JSON 鍵）：正則 `positionRound[^一-龥]{0,20}([一-龥0-9]{2,12}區[^"|]{2,30}?)[^0-9]{0,120}?"\s*,\s*"(2[0-9]\.[0-9]{3,9})"\s*,\s*"12[0-9]\.[0-9]{3,9}"\s*,\s*"21"` — **逗號後空白有無兩種變體都要 `\s*` 容許**（只寫 `", "` 會漏抓一半）。同頁抽 `此(?:房屋|空間)在(\d+)天前發佈`、JSON-LD `"price":(\d+)`、格局/坪/型態從 innerText。pin 覆蓋率約 97%（無 pin＝純文字刊登）。~1s/頁、3 分片並行 3114 件約 20 分。
- **租賃型態類別正則必須含全類別詞** `整層住家|整棟|獨立套房|分租套房|共生公寓|雅房`——漏寫「分租套房」「雅房」會把它們整批歸進空白類（實測 590/3114 汙染）；類別錨點用 `台北市.{1,8}?區(類別)` 先取（頁面其他處也有類別詞，裸搜會誤捕相邻推薦件）。**Ed 11-16 指定：投資類報告的租金參考＝分租套房（不用整間/整層）**，不足 3 筆才依序以獨立套房、雅房補列並標註類別；參考租金帶＝800m 內分租套房月租中位。
- **相似配對排序（租屋参考）**：先群組（套房/整層1房=studio 群、整層住家=whole 群，**<7坪整層住家視為套房類**）→ 坪數差分級（≤50%、≤100%）→ 電梯目標同電梯型態優先 → 距離。電梯大樓或 ≥18 坪目標以整層為先、小坪無電梯以套房類為先；排序把 studio 插進 whole 中間是錯的（Ed 類比 15-18 坪電梯件配 6 坪套房＝ apples-to-oranges）。距离上限 3km 取最近 3 筆＋800m 同類刊登月租中位作參考帶。
