---
name: tw-property-listing-scan
description: Use when scanning Taiwan normal-sale property listings.
version: 1.1.0
author: H
license: MIT
metadata:
  hermes:
    tags: [taiwan, real-estate, scraping, web]
    related_skills: [tw-auction-property-scan, blocked-page-recovery]
---

## 收工鏈正確性三閘（合併／詳情池／狀態欄位）
- **合併鏈禁吃舊中間快照**：下游 merge 讀的每個中間檔（pending／gone 類）必須由鏈內一個 build 步驟從「當下」的上游產物（buckets 類）重建——上游腳本只 dump 自家產物、没人重建下游輸入時，merge 會默默吃掉上一輪舊檔，報告數字與本輪判定脫節。收工鏈每步都要在同一腳本內串死順序，跑完整鏈冪等重跑一次確認數字收斂。
- **多源詳情池合併以「有無 raw 完整記錄」為第一排序鍵，ts 只做同級 tiebreaker**：跨來源時間戳格式不同時字串比大小必誤判（精簡格式＞含分隔符格式），無 raw 的簡配記錄會蓋掉有 raw 的完整記錄，造成「詳情未抓／raw缺失」假標籤。寫法：`rank=(有raw?1:0, ts)`，比較用 rank 不用裸 ts。
- **同一語意欄位跨來源欄名會漂移**（status／http_status／http）：HTTP 狀態判定必須列舉全部來源欄名後再判 404／200，漏讀會把真下架誤歸「缺件」、把缺件誤歸在售，兩邊都污染報告分類。

## 雙源完整性閘＋缺口清單紀律（預篩池／報告管線每次重建後必查）
- 預篩池重建後**逐源計數**（591／信義各自 >0）才准進報告：預篩腳本漏接某源那一腿（如只讀 591 清單）會讓該源在報告靜默掛零，計數閘立即抓到。
- 詳情缺口清單必以「最新預篩池 × 全部詳情資料源（各 details jsonl 聯集去重）」計算；禁用 raw 檔存在性覆核或舊待抓清單——前者高估、後者漏件，都會誤報「已抓齊」。進度宣告一律以重算為準。
- 歷期登記簿比對：報告腳本必須先讀上期簿再產出；本期簿更新是報告**之後**的獨立步驟（先覆寫＝本期比自己，逐件差全錯）。
- 信義詳情腿接法（houseNo 主鍵、正式網域 URL、座標實算、bsinyi 節拍）見 references/sinyi-detail-leg.md。
- 雙源合流後分流來源一律用**顯式來源欄位**（src）判定，禁由代碼格式推測（各源代碼格式不同且可能相撞）；跨源重複判定必以完整地址（含巷號）＋價格比對——僅同路名同價格者多為同路不同巷的假重複，證據不足不刪件、保留並註記。

## 591 詳情 URL 格式＋批量抓取前試射紀律（寫抓取腳本前必讀）
- **批量抓詳情前先單發試射**：拿到 200＋真實內容（ld+json∕關鍵欄位）才准批量。URL 格式靠猜＝恒 404，且**燒完整日額度才發現**（詳情恒 404 比 200 空殼更誤導：列表頁正常、只有詳情全滅）。
- **591 租屋詳情真格式**：`https://rent.591.com.tw/{pk}`（pk＝列表 `href` 的 8 碼掛牌號）。猜的 `list/rent.html#/detail/1-{pk}`、`/rent/detail/...` 全 404——SPA hash 路由不是可抓的詳情頁。售出詳情另有格式，各自試射。
- **欄位完整性**：來源 API 自帶座標就直通入 lat∕lng 一級欄＋payload 記 `coord_src` 出處；來源無座標才用本地門牌庫插補；**禁塞中心點 fallback**（冒充實址）。宣稱「這欄有資料」前先 `COUNT(col IS NOT NULL)/COUNT(*)`——**有欄 ≠ 有實填**（一級欄存在但全池 0 實填的隱形缺口真實發生過）。

## 信義（sinyi.com.tw）列表腿：全市長掃要訣
- 銷售列表＝Next.js：每頁 `__NEXT_DATA__` JSON 帶 `buyReducer.list`（18/頁）＋`totalCnt`，**每件掛牌自帶 lat/lng＋全地址**——距離圈選以掛牌自帶座標算直線距離，不另做地址 geocode、不用 HTML 選欄。
- 租屋列表＝老 jQuery/PHP 棧：HTML 無內嵌資料（items 由 ajax 帶入）——先 grep 頁面 JS bundle 反組譯 ajax 端點才開掃，對空 HTML 硬掃＝白跑。
- 完備性閘（不遺漏）：以站方 `totalCnt` 推預期頁數（ceil÷18）、掃到空清單才算完；掃完實收筆數對帳 totalCnt，不符報差異再開新腿補。**給 max-pages 魔數預設後從中途收工是完備性最大事故源**——上限必由 totalCnt 推導。
- 列表頁同守抓取雙存鐵令：raw 全文（gzip 落 raw 層）＋全欄位 payload。
- 空殼判定以**解壓後**位元組數計（實頁 ≈400KB → gz 僅 ~80KB）——拿 gz 檔大小判空殼會全數誤報。
- 運載：sidecar 瀏覽器腿第 2 頁起 ERR_BLOCKED_BY_CLIENT（自拦非站方擋）→ 別在瀏覽器軌戀戰，改 **curl_cffi impersonate 走 egressd 桶**直接 200 實頁；爬蟲必用 egressd 的 .venv python 起（系統 python 無 curl_cffi，誤選起程秒退——起程前先驗匯入）。
- `pkill -f <pattern>` 重啟腿時：pattern 常命中自己 shell 的命令行 → 兇手 shell 自己被 SIGTERM 砍死；用不會出現在自身命令的字樣，或先 pgrep 排除己 pid。
- 報告归类：無法定位件**不刪**——進報歸「需人工處理」附掛牌原始連結由 Ed 自行處理；邊界帶（半徑±10%）做雙源核對（掛牌座標 vs 地址 geocode），兩源差 >100m 停件標記，不硬切。

# Taiwan normal-sale property listing

> 子任務「以某地址為中心 N km 內」掛牌＋實價聯查：中心錨定、門牌 geocode 階梯、lvr 季包口徑、代理形態判定與交付驗證 → `references/nearby-radius-survey.md` scan

## 591 詳情頁三坑（01-01 實測，Task0101A）
- curl 抓 sale.591 詳情頁＝SPA 空殼（200、~215KB）：無『型態/樓層』欄，資料只在 ld+json（geo、address、floorSize=坪、offers.price=元、numberOfRooms）＋fields 十來欄。樓層/形態判定必須用**列表 payload 的 floor 欄**（『整棟/xF』『nF~mF/xF』）＋標題關鍵字；詳情只供 geo/總價/坪數校正。
- 詳情 ld geo（業者 pin）**大量不準**：209 件僅 14 件落在同路/巷門牌帶 ≤150m。校準法＝geo 對同路名（或同巷）門牌點集最小距離 ≤150m（巷 50m）才通過；對『簇中心』比較無意義（長路簇中心離任何點可達 500m+）。門牌庫本身有路段缺口（勝利路南段、大學路東段無點），無校準源≠座標錯，列待查證。
- klingon app API（tb.591.com.tw/klingon/v2/...）實測 404，勿再試。

## When to Use
Scanning 正常銷售 (non-auction) 房屋/土地 listings on Taiwan broker sites: site-availability checks, price comparison, land hunting (台南/高雄 etc.), or building listing inventories for Ed. 法拍 objects belong to tw-auction-property-scan, not here.

Find and scrape 正常銷售房屋/土地 listings (not auctions — for 法拍 use tw-auction-property-scan). Ed's standing deliverable: plain-text file in ~/purchase/ listing sites + ready-to-use search URL patterns; every object entry gets its URL.

## Working sites (verified anonymously, 2026-10)

| Site | Entry URL | Method |
|---|---|---|
| 591中古屋 | `https://sale.591.com.tw/?regionid=<id>&firstRow=30&shType=list&page=N` | browser SPA — see §591 full-collection recipe |
| 591土地 | `https://land.591.com.tw/list?type=2&region=15&kind=11` (15=台南) | browser; map mode=in-sale / mode=real-price |
| 信義房屋 | `https://www.sinyi.com.tw/buy/list/<英文縣市>/<郵遞3碼>-zip[/頁碼]` | browser DOM 分頁爬（見 §信義房屋全量掃描正典）；列表 API 有 reCAPTCHA 勿打 |
| 屋比Housefun | `https://housefun.com.tw/buy.html` | web_extract OK (price/ping inline) |
| 永慶 | `https://buy.yungching.com.tw/list?searchtype=1` | browser (JS list) |
| 有巢氏 | `https://www.u-trust.com.tw/CaseBuy/List.aspx` | browser |
| 住商 | `https://www.hbhousing.com.tw/buyHouse` | browser |
| 台灣房屋 | `https://www.twhg.com.tw/object_list-A.php` | browser |
| 太平洋房屋 | `https://www.pacific.com.tw/Object/ObjectList` | browser |
| 21世紀 | `https://www.century21.com.tw/` | browser |
| 東森房屋 | `https://www.etwarm.com.tw/houses?searchKind=buy` (root 404s) | browser, slow |
| House-Info (南台土地強) | `https://www.house-info.com.tw/Land.aspx` | browser |
| yes319土地 | `https://www.formosaking.com/037land/` | browser |
| 我家搜尋網 (品牌聚合) | `https://tslin.com.tw/` | browser |
| 房地王 | `https://housetube.tw/` | browser |
| 915愛屋 (土地廠辦) | https://www.houseol.com.tw/ | browser |
| 580不動產 (基隆單店) | https://www.580house.com.tw/sell_item/?ObjType_var=土地 | browser; Keelung-only inventory |
| 好房網買屋 (goodhouse替代) | https://buy.housefun.com.tw/ | browser; goodhouse.com.tw itself times out |
| 內政部實價登錄 | `https://lvr.land.moi.gov.tw/jsp/index.jsp` | browser, server-rendered |

Blocked — do not retry via browser_exec: Homebox (JS shell only), 8891房屋 (shut down), 太太房屋/EThouse/土地123/arbutus/realprice.org.tw (domains dead), buy.cthouse.com.tw (403 even with session cookies — 中信 search subdomain unusable).

## Crawlee escape hatch (verified 2026-10-28) — Cloudflare/JS-wall sites
`~/.hermes/scripts/crawlee_render.py <url> [wait_ms] [--links regex]` — Crawlee PlaywrightCrawler with its built-in fingerprint suite breaks 樂屋網's Cloudflare managed challenge that headless CDP cannot (no Jina key, no account needed; runs from residential IP).
- Venv: ~/.hermes/cache/scratch/crawlee-venv (crawlee 1.11 + playwright chromium-1248; if pruned: python3 -m venv + pip install "crawlee[playwright]" + playwright install chromium).
- Crawlee 1.x API: `browser_launch_options` (NOT browser_type_launch_args); fingerprint generator on by default; a 404 from Crawlee means you PASSED Cloudflare (origin answered) — wrong path, not blocked.
- Working URLs: www.rakuya.com.tw/sell/result (住宅買屋列表), commercial.rakuya.com.tw/land/buy (全台土地), www.cthouse.com.tw (中信主站 OK, 但 buy.cthouse.com.tw 403).
- 樂屋 aggregates 中信/21世紀/大家房屋 franchise listings — another reason 中信 own site is low priority.

## 掛牌狀態查證（「已成交與否」）——先查標的再做事
- 以特定標的物為中心的比較/評估任務：**第一件事先確認該掛牌現況（在售/已成交/已下架）**，已成交就不用做後續免得做白工；結論附可重現證據（渲染頁文字＋有效期＋截圖）。本機 IP 被限流時 BFF detail 可能回 `data=null`，以真實瀏覽器渲染為準。
- 「已成交」字串誤讀三大來源（都碰過）：① HTML 樣板註解 `<!--列表已成交模板引擎-->`（每頁都有）② 頁面下方推薦物件卡角標「該社區近期已成交O房」（讲的是別個案）③ 麵包屑 `… 2000-3000萬 > 當前房屋（S########）`（價格帶斷句，不是成交價）。
- 判定「已成交」正確依據：掛牌主體區成交章圖（.stamp／img src*=sold）、價格區消失、或頁面已下架；推薦區/麵包屑/註解一律不算。
- 掛牌頁無公開變更歷史，Wayback 對 detail 頁 0 快照；「之前是否曾標成交」無法外部查證，不得宣稱。
- 快照與交付之間缺明細的每件代碼（常出現在 BFF detail 回 data=null/限流時）：**先分診「限流」還是「已下架」**——用瀏覽器同域 fetch `sale.591.com.tw/home/house/detail/2/<id>.html` 只看 HTTP status：404（標題「您訪問的頁面不存在」）=已下架、屬非在售、正確排除不需補列；200 但無資料才是抓取問題。任務6A 實測 47 件缺明細全是 404（已售出/下架），coverage 直接閉環免重試重抓。
- 瀏覽器同域批次抓取（BFF 被限流時的正解，帶著真實 session cookie）：從 sale.591.com.tw 頁內 `fetch(同域URL, {credentials:'include'})` 可绕過 curl 被限流的瓶頸。⚠ js() 的 IPC 回應上限約 5 秒，長迴圈必用「背景跑＋輪詢」：`js("void (async()=>{...; window.__R=JSON.stringify(out);})();")` 立即回傳，再用 Python 迴圈每 5 秒讀 `window.__R || 'P'`（每次 js() 都是獨立短呼叫）。詳情頁 SSR 內含 `application/ld+json`，可直接抽 geo.latitude/longitude、floorSize(權狀坪)、price、address、buildingAge、additionalProperty（建物形態/格局）——比解析 innerText 稳定。補列的中心件寫 sidecar json（center_row_6a.json）由報告腳本自動合併，不手改彙整檔。

## 單一標的掛牌追蹤（每日看門狗，追蹤至成交/下架）
- 需求形態『每日追蹤 <591-id> 到賣掉』＝no_agent cron 腳本（`~/.hermes/scripts/watch_<代號>.py`，cron script 路徑相對於 scripts 目錄），每日一班排程、deliver 指定群，**僅變更時 print**（stdout 空＝靜默），`state.json`＋逐日 `history.jsonl` 落任務資料目錄。
- 價格/狀態抓取正典＝桌面詳情頁 JSON-LD `"price":(\d+)`（JSON-LD 只含主標，innerText 抓『…萬』會誤命中推薦案）；狀態三態見『池新鮮度與下架偵測』段下架判定正典。
- 告警事件與動作：①價格變動（列新單價並附同街廓中位對比）②下架＝連續兩班「物件不存在」才宣告（疑成交/撤牌），宣告前後必跑『同一物件有無其他連結』覆核程序找重掛活件（BFF list 無 keyword 參數、SSR 列表关键字頁 404、communityId 列表頁 404——找同社區/同實體一律走掃描池物理鍵 grep＋跨平台 SERP）③已售出章。下架/成交告警後問 Ed 是否停追，勿自行取消 cron；歷史下架編號不得回收。
- 用戶要求「搜尋相同廣告」時的全量法＝拉完整個行政區 BFF 待售列表（`shType=list&firstRow` 分頁到空頁、去重）再本地比對（關鍵字路由 404、BFF `keys=` 被忽略、列表 address 只到路段無門牌）；物理鍵用 BFF 詳情 `ware` 節點（`price`萬／`area`坪／`floor`／`street_name`／`lane`／`addr_number`，非 building_area/current_floor 欄名）：同路段＋門牌號相同 或 同路段＋建坪±0.6＋同樓層＝疑似同件；同巷不同樓層＝不同戶（記入 README 免重複追）。門牌號相同必須以「路名＋（巷號）＋N號」完整比對且要求號後不緊接「巷/弄」——只比路名＋數字會把「合江街29巷29號」與「合江街29號」誤判同件。照片跨平台皆經重壓縮，位元組/pHash 比對不可靠——疑似同件附兩端連結交用戶肉眼判，勿宣稱自動照片比對。完整接線（狀態機、雙班下架、下架後逐班 MOI 實價追登錄價、整區掃描成本）見 `references/single-listing-case-watch.md`。

## 591 full-collection recipe

### 591 BFF JSON API（全量掃描正典，免瀏覽器）
- `https://bff-house.591.com.tw/v1/web/sale/list?regionid=<id>&price=<min>_<max>&type=2&firstRow=<off>`，curl 直取，回應帶 `total`＋`list[]`（純列表不加 price 過濾時走 `shType=list`、結果在 `data.house_list`，每頁 30 筆直到空頁；頁間會出現重複 id，必以 houseid 去重；列表項面積欄正典＝`area`（另有 `unitprice`＝萬/坪、`shape_name`、`address`；**沒有 `info_ping` 欄**——讀 info_ping 全 None 會整份報告坪數開天窗；`area` 值是純數字字串如 '82.52' 不帶「坪」字——坪數解析器若只認「N坪」會静默全 None，必加純數字分支）；詳情頁現行結構：BFF detail 回傳 JSON 的 `ware`/`location` **直接在頂層，沒有 `data` 信封**——讀 `j['data']` 得 None、全欄位靜默空且不報錯，最易誤判成「被封鎖」而白跑數輪全量重掃（新寫詳情解析器前，先串連單筆印出頂層 keys 再動工）；頂層 `status` 常為 0 與有效性無關，勿當閘門。欄位：`ware.area`＝權狀坪、`ware.floor/allfloor/houseage`、pin 在 `location.lat/lng`（字串需 float）；`buy.591.com.tw/<id>-house-all-sale.html` 對 requests 只回 ~380 bytes JS gate 空殼，SSR 抓 hid_area 之路已死，勿再試）；`type=2`＝中古屋（新建案/廣告混入時用類型欄過濾）。城市 regionid 對照內建於掃描腳本。
- **併發上限與快取（實測）**：詳情端點高併發（8 執行緒起）回空 body（`Expecting value: line 1 column 1`）而單筆請求 200 正常＝限流非封檔；正解＝ThreadPoolExecutor ≤3 workers＋對空 body/異常退避重試×4（先確認 envelope 讀對、單筆能回 200，才不會把解析 bug 誤診成封鎖而白重掃）。⚠連續抓取被 BAN 後（單筆探測 200、批量連抓持續失敗）解 BAN 要一小時以上，當日硬撑重試迴圈只會延長窗口——正解＝收工改排**離峰單次**（深夜 no_agent cron）補抓，開跑前仍先單筆探測確認 200 才跑批量。列表端點可用行政區×頁窗平行（實測 9 區×10 頁無事，比串連快約 20 倍）；補跑報告用列表快取（TTL 3 小時）跳過重掃。
- **591 租賃列表缺「樓層」的回填法（1127A 11-29 實測）**：列表 API（rent list）常不帶 floorName；逐件抓行動頁 `m.591.com.tw/v2/rent/{hid}`（curl iPhone UA，~7s 間隔），正文 SEO blob 有引號包裹的 `"2F"`/`"3B1F"` 或中文 `"三樓"` token 可抽；404＝已下架（記錄不重試）；命中率約 86/143，其餘頁面未公開。桌面 rent.591.com.tw 頁內無 floor JSON、BFF rent detail 舊路徑已 404，勿再試。內政部租賃 CSV 有官方「出租型態」欄（獨立套房/分租套房/分租雅房/整層主租），篩套房用它、勿再用建物型態啟發式。
- **交付閘門：報告欄位整節全是「?」＝資料來源欄位名／結構變了，停交付先驗欄位、驗完再發**——流程固定「產出→自驗（grep 占位符計數＝0）→交付」，不得先交付再修再重送。
- **分頁坑（實測定案）：`page` 參數被 API 無視**——換任何 page 都回同一批 30 筆，全量掃描會誤「完成」而只收到每檔前 30 筆。真正的位移是 `firstRow`（0-based；0/30/60 零重疊、高偏移正常）。遞增 `off += max(len(list),1)`，`off >= total` 停。**⚠11-13 BFF 新行為（5A 重掃事故）：firstRow 超過篩選 total 後不再回空，而是靜默解除 price 過濾洩回全市清單（total 欄同步跳成全市數），`if not lst: break` 防不住——迴圈條件必須 `while total is None or off < total`（第一頁 total＝篩選後總數），且寫入前逐列驗 `lo <= float(row['price']) <= hi` 防呆；有二次過濾（距離/形態）的舊管線污染會被掩蓋但池灌水，同型迴圈皆要補。**掃完必核對 jsonl 筆數 vs Σ各價格帶 total**——差一個數量級即分頁在靜默重複（曾 3 萬筆量只收到 1.5K 而不自知）。
- 列表列欄位：`houseid, region_name, section_name, street_name, address, price, unitprice, area, build_purpose, shape_name, room, houseage, floor, community_name, title, has_carport, is_pro_advertisement, posttime`；**`posttime`（epoch）＝掛牌上架日正典**——回答「掛了多久」類問題一律用 posttime（比對掃描日），嚴禁由 houseid 大小推估掛牌時長；舊 id 下架改掛新 id 時，掛牌期從舊 id 的 posttime 起算並註記「曾下架重掛一次」；谈判/報告中的時間性論斷必須有 posttime 或掃描差集佐證，無據就說無據。**`street_name` 可能整池全空（實測 0/19392）——地理預篩一律用 `section_name`＋`address`，別信 street_name 有值**；`has_carport==1` 於報告標 Ⓟ（總價與單價含車位，參考值）。`area` 是列表頁使用坪——嚴守坪數口徑（見任務3A 段）：凡進獲利/單價比對的報告一律用詳情頁 `hid_area` 覆寫；純「每區前10」速覽表沿用列表值並註明口徑。
- **屋主自售（屋主刊登）正典參數 `shType=host`**：SPA URL 與 BFF 皆可用（`bff-house.591.com.tw/v1/web/sale/list?regionid=&section=&type=2&category=1&shType=host&firstRow=<off>`）。頁面上該篩選不是 checkbox，是 `.tab-container` 內的 `div.tab`（文字『屋主刊登』），點它 URL 才寫入 `shType=host`。此模式回應結構與一般 list 不同：列在 `data.house_list`、total 在 `data.total`（字串），結尾可能混推薦列勿計入。詳情頁 URL 正典：`https://sale.591.com.tw/home/house/detail/2/<houseid>.html`。屋主刊登池仍有同物件多筆複掛（同地址＋權狀坪±0.15＋同樓層＝同標的），交付清單必去重合併並註記重複筆數。**⚠報告連結禁用 `https://buy.591.com.tw/<id>-house-all-sale.html`（Ed 11-28 指正：會導錯頁），一律 detail/2/<id>.html**；資料檔若已存舊格式，報告腳本載入時以 id 重建 url 覆寫（1127A report1127a.py 做法）。同場查證紀律：報告被點名某件「似乎已下架」時，逐件（含同批可疑件）跑 BFF detail ware 空判定＋當日二次探測確認，剔除後在【與上期比較】單列「下架：<id> <地址> 前價」，且**重產報告後才重發檔**（教訓：先發了舊檔再修，必須明標「更正補發」）。
- **591 篩選參名探索紀律**：BFF 靜默忽略未知參數（換參名 total 紋絲不動或僅微動）——嚴禁靠猜參數名比 total 驗證；正解＝瀏覽器開 SPA、等 JS 就緒、點目標控件，讀 `location.href` 並 hook `window.fetch`/`XMLHttpRequest.open` 捕獲實際 BFF 請求 URL，參數照抄。行政區 section id 也是點區後從 URL 讀（例：高雄鼓山=247）。
- 管線正典：掃描 `~/Task3/scripts/house_scan_1103.py <市> [<市2>...]` → `~/Task3/data/scan_1103/<市>.jsonl`（產出即落任務目錄，勿只存 scratch）；報告 `~/Task3/scripts/house_report_1103.py <市> [date]` → `~/HousePurchase/正常銷售房屋-<市>-<date>.md`（每區總價最低前10＋單價最低前10，單價＝總價÷坪本地重算，Ⓟ 標記；腳本正典副本另存本技能 `scripts/house_report.py`，Task3 目錄遺失時由此還原）。

### 591車位（kind=8，12-01 驗證）
車位不是 category，是 kind=8：BFF `web/sale/list` 傳 `{'type':2,'kind':8,'regionid':1,'section':N,'firstRow':off,'shType':'list'}`（Referer sale.591.com.tw；列表欄位同房屋：price=總價萬、area=坪、carttype/cartmodel=坡道/塔式/平面＋車型）。詳情頁與房屋同路徑 `sale.591.com.tw/home/house/detail/2/<id>.html`；座標用 SSR 詳情頁 regex `"latitude":`/`"longitude":`（免 BFF detail 限流）。信義車位＝Task3 信義池 `build_purpose=='車位'` 但混入「含車位價住宅」，須面積≤30且價≤2000萬前置濾除，再抓 buy/house/<code> 詳情確認。

### 591／信義 出租車位（12-02 驗證）
出租車位 BFF rent/list 無資料，正源＝rent SSR 列表 `rent.591.com.tw/list?region=1&section=N&kind=8&page=P`（分頁卡片 split `<div class="item" data-id="`；卡片常缺價→詳情頁 `rent.591.com.tw/<id>` JS `"price":(\d+)` 補；詳情「車位類型」欄（機械層/平面…）regex `車位類型[^一-龥]{0,8}([一-龥]{2,12})` 是形態最可靠訊號；座標＝詳情頁 unicode-escape 後 `"地址","2x.xxxx","12x.xxxx"` 三連組正則）。信義租賃池無 build_purpose=車位 結構欄，靠標題含『車位/停車』篩選，詳情 `www.sinyi.com.tw/rent/houseno/<code>` 無 __NEXT_DATA__——座標埋在 SSR JS：`'(12x\.\d+)'\s*==\s*''[^']*'(2x\.\d+)'`，形態詞（坡道機械/坡道平面/機械/塔/平面/坡道）直接在 HTML 文字中找。車位形態三類判定（坡平｜機械｜平面但入口機械）文字優先序：坡道機械/坡機→機械；坡道平面/坡平→坡平；機械詞＋平面詞並現→平面但入口機械；倉儲式→機械；單機械→機械；單平面/坡道→坡平；餘未標。Ed 12-02 口徑：出售與出租車位報告一律排除純機械車位（坡道機械屬之；「平面但入口機械」車位本體平面保留），排除在報告/追蹤層做、池不過濾不刪。

### 車位其他來源評估（擴源調查正典結果，接線前照抄免重測）
- **停車市場 ohmi.com.tw**（車位專門平台，Shopify，出租＋出售都有、形態詞在標題）：`/collections/<handle>` 與 `products.json` 回 429（bot 牆），但 **`/search?q=<市><區>` HTML 回 200、每頁 ~44 products**。Shopify 搜尋是逐字詞組比對商品標題（標題＝地段名）——query 摻「車位」兩字必回 0，必須用「台北市中山區」純地段詞組；混 Times/全時連鎖商用停車場，按關鍵字剔除；詳情頁僅地址無座標 → 定位走 DoorDB。
- **永慶車位列表**：`buy.yungching.com.tw/list/<市>_車位`（建物類型直接寫在路徑，中文 URL-encode）用**永慶房屋腳本同款 Googlebot UA** 即 200，物件卡帶「坡道平面/坡道機械」結構化文字；`rent.yungching.com.tw` 連 bot UA 都回 202 空 body（租賃側另有 challenge）→ 永慶出租端要真實瀏覽器分頁。
- **台灣幸福租 rent.twhg.com.tw**：房屋類型確有「車位」（meta keywords 含租車位），但站體是 SPA——任何列表路徑猜測都 fallback 回同一 369KB 首頁空壳、表單控件不在主 DOM，API 未逆出（成本最高，列備選）。
- **PTT**：全站搜尋 RSS `/search/RSS.xml?q=` 回 404；找板上手動挂牌（含車位月租文）走版面 RSS `bbs/<版>/index.RSS.xml` 全掃＋標題篩。
- 樂屋 rakuya.com.tw：requests 403、headless 瀏覽器卡「Just a moment」——一律走本技能 Crawlee escape hatch。
- 測站前先驗域名：thegroup.com.tw、ehouse.tw、buy.newhouse.com.tw 皆 NXDOMAIN（憑記憶打域名必錯，見 Pitfalls）。
- **curl `--doh-url 1.1.1.1` 連續請求會被 DoH 限流（429＋body `local_rate_limited`）**：批量抓取用 requests＋t1127lib `dohpatch()`，curl 只用於單次探測。

### Fallback：瀏覽器 SPA（BFF API 不可用時；verified 2026-10-28, 高雄市 38 區）
- sale.591.com.tw is a SPA; URL params that WORK: `regionid` (17=高雄), `section=<區id>` (全 591 共用 id 系：台南 206-242、高雄 243-282；重建法見 references/591-rent-scan.md『Section-id 全城市映射』), `price=<min>_<max>` (萬, e.g. 0_500, 500_1000, 1000_1500, 1500_2000, 2000_3000), `firstRow=30` (REQUIRED for page>1 to differ — without it every page shows page 1), `page=N`. Sort params do nothing; no price-sort UI.
- No sort available → to get cheapest-per-district: iterate bands ascending per section, collect ALL pages of each band, stop escalating once ≥10 valid collected (cheapest-10 fully determined when a band boundary is crossed with ≥10 in hand).
- CRITICAL: when a filter yields 0 results the page shows cross-district 推薦 cards that look like real results. Always filter extracted cards by the district name string; count only district-matching cards toward the ≥10 stop condition (naive counting silently stops at band 1 with 0 valid for rural districts).
- Card parse: ancestor of `a[href*="detail"]` containing 萬; text is pipe-joined `類型|格局|權狀X坪|主建X坪|屋齡年|樓層|建名|區名-|路名|仲介…|價格|萬|單價萬/坪`; `( 含車位價 )` marker ⇒ unit price includes parking. Compute unit=price÷權狀坪 yourself.
- land.591.com.tw SPA pagination `?type=2&region=<id>&kind=11&page=N` works directly (no firstRow needed); ~30/page, full city sweep ≈ 120 pages.
- land.591 cheap 農地/魚塭 list cards show 單價 in **元/坪** (e.g. 4000) when <1萬/坪 — never trust the scraped unit; always recompute 單價=總價÷面積 in 萬/坪 at report time.
- Remote browser crashes every ~5-8 min (`no close frame received or sent`): keep batches ≤5-8 districts, append JSONL + flush per district, resume from crash point; if harness dir vanishes (`_stdout_get` missing) `mkdir -p` the named dir and retry.
- 信義房屋有路徑分頁（/buy/list/<市>/<zip>-zip/N，預設序不可改）；766住展 buy.houseol + housefun old URLs dead. 全量庫存＝591＋信義雙源（Ed 11-19 規則）。

## 591 真人化間距＋行為序列（core 軌，2026-12-28 PR#30 已併 main 9c6bf5d）
- 位置：core repo `realestate/humanize.py`（HumanProfile/HumanSession）＋adapters `HumanDriver`/`HumanSession`；cron_daily 跑 sale/rent 腿自動注入，transport 上報 humanize 身分（ua_guard 守門隨身分走）。
- 行為序列：進場頁 2~3 頁（首頁＋搜尋頁）先建立 cookie → 每頁前取間距 lognormal(中位≈28s、尾≈95s) → 每 3~5 頁穿插 1 筆真實詳情頁（機率隨頁數上升） → 每 ~7 頁長休 3~8 分 → 詳情失敗即棄那間、不殺整輪。
- 身分日輪替：seed=當日日期 → 抽一組三元組（curl target、UA、Accept-Language）；同日固定、隔天自動換。
- 被標記後的實測（12-28）：Float IP 同時被 591∕信義黑洞＝TCP 通但 TLS∕HTTP 無回應（真瀏覽器同死＝IP層非指紋）；此时禁再發任何 591/信義請求，等探測 200 復活。
- 回歸舊態＝注入 human=None（固定節奏、requests 原生 header）。scratch 手動探測 591 禁手寫 sleep 假真人化，一律複用 HumanProfile（裸UA＝事故，Ed 12-28 鐵令）。
- 驗證：tests/test_humanize.py（本地＋CI 綠）；實跑日誌 ~/TaskTNN591/run-*.log。

## 591 BFF 分頁陷阱與 3A 實價分母（2026-11-04 定案）
- BFF list API（bff-house.591.com.tw/v1/web/sale/list）**忽略 page 參數**（任何 page 回同批 30 筆）——分頁正典 `firstRow`＝0-based offset（0/30/60 零重疊、高偏移可用）；用 page 會每檔僅收 30 筆、總量縮水（實測 1465 vs 應有 ~25k）。
- 正常銷售房屋報告正典產出器 `house_report_1103.py 城市 [日期]`（讀 scan_1103/{城}.jsonl→~/HousePurchase/正常銷售房屋-城-日期.md；修正舊版單價榜總價/坪數欄錯置；Ⓟ車位規則保留）。
- 3A 實價分母修訂（Ed 11-03）：match3a.py/match_cy.py 一律 nearby 同型——候選 km≤2.0（<3件放寬3km 並註記），med2=中位（<3件＝None 不列比率），欄位 ratio2/med2/sale_lv；禁行政區中位。
- **任務3A v4 正典鏈與口徑（分母引擎換 geonear geo_pool、3km圓全列、圓內補抓、分母池健檢）全文見 `references/task3a-pipeline.md`**；分母池必排車位級小坪數與極端單價，否則中位被少数特例拉爆。
- 「以某地標為中心 3km 全列」類需求（台積電近距、夢時代近距…）＝同一套可複製接線：圓心一律 `DoorDB().geo('完整地址')` 取門牌級座標（勿手扒 door.db SQL），新增步驟與 `_ek` 覆寫順序見 task3a-pipeline.md『地標近距類別』段。
- 詳情頁欄位級過濾（土地所有權/權屬類要求）：591 新版詳情頁已無「土地權屬」欄（SSR/BFF 皆無），用瀏覽器逐件渲染判定——recipe 見 task3a-pipeline.md『詳情頁欄位級過濾』；搭配單價帶排序時分帶要在過濾後重建、驗收採預期序列比對（同檔『分帶排序』段）。
- 改格式需求（表格 HTML／連結可點擊的 PDF 清單）只換渲染器，口徑與排序邏輯不動；Ed 對 PDF 清單的預設版式＝項目清單、實價登錄與租賃參考**逐筆換行**（非串接），見 task3a-pipeline.md『PDF 版交付』；產出器與驗收見同檔『HTML 版交付』『PDF 版交付』。
- **「所有成果結合一起提供」**＝一個 zip（PDF 報告＋HTML 互動地圖＋KML＋**CSV 資料表**）另附 PDF 本體 inline；CSV＝每物件一列：591代碼/地址/區/權狀坪/總價/單價/樓層/屋齡/特徵措辭/強度/最近站+距離/次近站+距離/同址重複掛牌/591連結，編碼 utf-8-sig（Excel 中文不亂碼）。彙整檔（如 filter6a.json）是 units 鍵→id 清單＋rows 欄兩層結構，重建 CSV 時先探結構再寫；摘要數字（物件數/掛牌數/強弱件）一律當下實點，勿沿用舊訊息。

## 信義房屋全量掃描正典（Ed 11-19 立規：所有房地產/土地任務掃掛牌，除 591 外必掃信義）
- **URL**：售 `/buy/list/<英文縣市名>/<郵遞3碼>-zip[/<頁碼>]`、租 `/rent/list/...` 同構。英文縣市名取自 `robots.txt` 指向的 buy_list.xml（如 Hsinchu-county、Kaohsiung-city）；鄉鎮用郵遞區號（寶山=308）。`/buy/list/<市>/<鄉鎮英文名>` 與 `?page=`／`?pages=` 參數全是 404/無效假路徑——**分頁正典只有路徑 `/2`,`/3`…到 cards=0 為止**。
- **抓取法（首選，01-01 實測）＝列表頁內嵌 `__NEXT_DATA__`**：整城路徑 `/buy/list/<英文縣市名>/<頁碼>`（不帶 zip，每頁 18 筆）與 zip 頁同樣在頁內 `<script id="__NEXT_DATA__">` 帶完整列表：`props.initialReduxState.buyReducer.list`（每筆含 houseNo／地址／**latitude/longitude**／總價／格局等全欄）＋`buyReducer.totalCnt`（站方宣告總數）。curl_cffi `impersonate="chrome131"`＋全套 Chrome headers 即 200（直譯器用 egressd venv `~/Rebuild202612/hermes-egressd/.venv/bin/python`，內含 curl_cffi；系統 python3 沒有）。**座標內嵌＝半徑圈選免逐件 geocode**（品質優於 591 詳情 pin）。
- **完整性閘（不遺漏類任務必跑）**：開跑先讀 totalCnt，頁數＝ceil(totalCnt/18)，導航列最後一頁連結＝真實頁數鐵證；**爬蟲預設頁數上限會靜默截尾**（實測預設 200 頁上限只收 3,600/15,375＝23%，全程零錯誤），跑完必以實收筆數 vs totalCnt 對帳通過才可宣告掃完。
- **備援抓取法**：瀏覽器 DOM（`goto_url`→sleep 2.5s→抓 `a[href*="/buy/house/"]` 卡片，dedupe by code）。列表 **XHR API 端點**走 sinyiwebapi.sinyi.com.tw 且掛 invisible reCAPTCHA＋updateUserToken 綁 session——純 curl 打 API 不可行（與 SEO 頁內嵌 JSON 是兩回事）；web_extract 拿不到列表（script 標籤被渲染器剝除）。
- **租屋列表≠銷售**（2026-11-20 定案推翻舊結論）：`/rent/list/...` SEO 頁是**空壳**（所有 zip 都 0 cards、無總件數，不是真的掛零——11-19 寶山租屋「實測 0 件即為事實」的結論作廢；01-01 補驗：租屋列表頁連 `__NEXT_DATA__` 都沒有＝全异歩空殼，不同於 buy 列表頁有內嵌 JSON）。租屋正源＝sitemap `https://www.sinyi.com.tw/rent.xml`（全站在刊登 C 代號）＋詳情頁 `https://www.sinyi.com.tw/rent/houseno/<C代號>`（SSR，requests 直取免瀏覽器）：標題=`縣市+區+地段描述，租金N,NNN`（元/月）、正文 `坪數：N.NN坪`、`樓層`、`格局`、路段級地址（無完整門牌）。
- **代號識別**：6 碼代號（0557MT 類）＝信義自售委託（真正增量來源）；**BS/VS/CS/CT 開頭＋標題「非信義物件」＝同業协銷轉登**，與 591/其他站重疊率高，跨站去重必對照。
- 詳情頁 `/buy/house/<代號>` 是 SSR 可 curl：土地類可取「使用分區」（山坡地保育區丙種建築用地 等）與「地坪單價 N.N 萬/坪」；「單價詳洽」者以 總價÷ inferred 面積註記。
- **物件座標正典＝`__NEXT_DATA__` → `initialReduxState.buyReducer.detailData.latitude/longitude`**（contentData 同值）。**禁抓頁面 HTML 第一個 lat/lng**——詳情頁最大 JSON 塊常是 `tradeData`（附近實價登錄比較＝另一成交案座標），抓到它會把比較案當成本物件位置（11-21 5A-4 事故：同巷 10m 物件被報成 966m，2 案皆然）。防呆：取出座標後與掛牌地址路段交叉驗證，偏差>500m 即疑抓錯區塊並回報。
- **與 591 池重疊比對**：路段 core（剝門牌號）＋總價±3% 命中＝重疊；11-19 新竹寶山實測信義 72 件在售中 44 件（61%）591 無對應——Ed 要求雙掃的主因。增量件照樣進 geo/距離/估值鏈。
- 掃描產物落任務目錄（sinyi_sale_<區>.json），與 591 池同層保存；報告資料源欄必列「信義房屋」。

### 腳本化正典（Ed 11-19 固化；11-20 起掃描一律走腳本，勿再手扒瀏覽器）
- 掃描器 `~/Task3/scripts/sinyi/sinyi_scan.py <市中文名> [--mode sale|rent] [--zip 308] [--refresh] [--nodetail]`：sale＝Playwright headless Chromium（venv＝`~/.hermes/installs/5871dde52aa74c7f/environments/c2e8246c8d4643b8b143536df9421bfa/venv/bin/python3`，已裝 playwright+chromium；系統 python3 裝不上）逐郵遞區號路徑分頁爬＋詳情頁 requests 補土地欄；**rent＝走 rent.xml sitemap＋houseno 詳情 SSR（免瀏覽器），全域快取 `data/sinyi/_rent_all.jsonl` 按代號增量、城市池按 city 过滤後整體重寫（自然淘汰下架）**。輸出 `~/Task3/data/sinyi/<市>_{sale,rent}.jsonl`。全部 20 縣市 SLUG 內建；郵遞區號清單自動從 buy_area.xml 取（快取30天）。
- 每市一鍵：`bash ~/Task3/scripts/sinyi/run_city.sh 台南市 高雄市`（sale+rent 都跑；lockdir 防重入；完成自動寫 pool_registry.json 新鮮度）。
- 分頁上限坑：網站 SEO 分頁可達 40+ 頁（实测 700-zip 共44页），crawl 預設 max_pages=200、連續2空頁或整頁零新件才停；cards 必須限定 `[class*="list-item"]` 內，否則收進推薦模块污染。每次改分頁邏輯先拿單 zip 驗證頁數。
- 委外掃描（scanner bot，Ed 11-19）：cron job `sinyi-pool-daily`（profile=scanner，每日02:30，no_agent 零 token）跑 `~/.hermes/profiles/scanner/scripts/sinyi_daily.py` → 讀 `~/Task3/data/sinyi/cities.txt` 城市清單、detached 啟動 run_city.sh（可跑數小時）、結果投 TG Home。要新增城市只改 cities.txt；要把 591 池刷新也委外，在同一 runner 加腳本即可（需 Ed 同意，591 全量重扫成本高）。
- 報告端載入器 `sinyi_load.load(city, mode, pool591_rows=591原始池, keep_all=False)`：591 相容列＋`_overlap591`（路段core＋總價±3%）；預設只回增量。
- 已接入管線：3A `tsmc5/select3a.py`（信義候選合成 det、id=SY-<代號>、走同一 target_coord/ratio/fab 鏈；report3a_v3 標 Ⓢ＋「信義房屋 原始刊登」）；3C `c3/report3c.py` 自動附錄「信義房屋土地增量」（SINYI-代號＝永久識別號、≤1500萬、排重疊、DoorDB 定位＋fab 距）。**跑 3A/3C 前先 run_city.sh 保池新鮮（池新鮮度閘照樣適用）**。
- 解析坑：土地卡地址尾部会黏「土地地坪NN.NN坪」→ scan/load 兩端都 regex 剝除；`--` 佔位值載入時清空；雙價取低＝現價；建坪欄可能無豎線分隔（regex 容許）。

## Pitfalls
- **「以某地址為中心 N 公尺內」類任務，中心與標的定位座標開工前必交叉驗證（Ed 01-01 口徑）**：地址型定位＝門牌庫實測座標（±3m／近號±20m）為首選，比拿地址再跑第三方 geocode 互比有意義；來源直接給經緯度（Ed 給值／地圖 pin）＝必與 OSM 點座標交叉校正。⚠門牌 CSV 非各處皆地面真值——實測 tpe_door_202611.csv 台北市中山區合江街一带 e/n 系統性偏移 ~650m（11-21 Ed 實地糾正，5A-4 全盤作廢重跑；巷內相對幾何正確但整段擺位錯）；大地號（學校／廟宇／廠區）門牌點＝臨路角≠幾何重心，語意不同不互為反證。兩源差 >100m 或語意不合（多邊形重心 vs 地圖 pin vs 門牌角，方法差可達 500m+、各自都「對」）→ 停，列出各源數值＋語意差異請 Ed 裁中心取哪個，勿自選（Ed 01-01 成大中心即由 Ed 從 Google pin／OSM 重心／門牌點三數中指定）。
- **路段／巷弄 centroid geocode 自建字典必以行政區為 key**：門牌開放資料自帶「地址-行政區域代碼」欄，不加 key 則跨區同名路段（中山路／青年路／勝利路…）全併入同一鍵，路段平均點把遠區掛牌無聲拉進圈選範圍、膨數倍（台南實測 2km 圓 1386 筆 vs 真實數百，善化／新營件被拉進市中心）。命中點須落在掛牌 town 同行政區才收，否則丟棄重查；centroid 點只當寬候選層（Ed：座標不可估算、會差太多），圈選終判＝門牌級實測座標或詳情 pin。
- **lvr 面積欄單位全為平方公尺**（『建物移轉總面積』等）：自建比較池時入庫即換算並改命名（ping=㎡/3.30575）；任何坪數帶過濾前先驗單位——以 總價 ≈ 單價(萬/坪)×1e4×坪 回推比對。單位錯不會報錯，只會讓 15~35坪 圈選實際收到 15~35㎡（≈4.5~10.6坪）、樣本帶全錯且中位偏離；樣本數或中位異常時先疑單位再疑半徑。
- Never probe broker domains from memory — most remembered ones are wrong (信義=sinyi.com.tw not global.com.tw, 住商=hbhousing.com.tw not house.com.tw, 太平洋=pacific.com.tw, 樂屋=rakuya.com.tw). web_search "<品牌> 官方網站 買屋" first, then probe the found URL.
- Distinguish local DNS filtering from a dead domain: query `https://cloudflare-dns.com/dns-query?name=<d>&type=A` with `accept: application/dns-json`. NX there = truly dead; resolved-but-local-fail = DNS block → fetch with `curl --resolve <d>:443:<ip>`.
- **本機 DNS 掛掉時讓 requests 整個管線續跑**：monkeypatch `socket.getaddrinfo` → 用 DoH JSON（`https://1.1.1.1/dns-query?name=<host>&type=A`＋`accept: application/dns-json`，失敗退 `8.8.8.8/resolve`）解析後回傳固定 tuple，host→ip 快取、純 IP 直通。⚠判定「系統 DNS 死活」的探測**必須用真實公域名**（如 www.google.com）——`localhost` 走 /etc/hosts 永遠解析成功，拿它做死活測試會誤判「DNS 正常」而讓補丁永不啟用、管線整晚靜默失敗（1127A 事故）。
- **591 BFF 靠猜參數組合的回應是 HTTP 200＋空 list（不是錯誤）**——列表空且 total 欄異常時先懷疑參數集，照抄真實頁面請求（見『591 篩選參名探索紀律』），勿把空結果當成「該區無物件」寫進報告。
- Slow sites: new_tab raises navigate timeout but the page keeps loading — wrap new_tab in try/except, sleep 10-15s, then js() anyway.
- js() selectors with nested quotes break: use escaped double quotes inside the JS string (`'a[href*="detail"]'`) and avoid f-string interpolation of selectors containing quotes. Any js() expression containing `\n` (JS regex/split) must be a Python raw string — a plain string bakes a real newline into the JS and it silently returns empty.
- 591 list pages render 0 detail links until JS settles; wait ≥10s and count `a[href*="detail"]`; land list lazy-renders — title check ("台南市土地買賣") is the reliable load signal.

## 任務3A 跨縣市合併與範圍型分組（嘉義縣市 2026-11-02 定版，正典 scratch/cy3a/*_cy.py，持久副本 ~/Task3/scripts/cy3a）
- 兩縣市合併一份報告：sales/rent 腳本 CITY=('市','縣') 雙前綴掃描（region=12/13）；租盤池/計數全用 f"{市/縣}{dist}" 複合鍵。
- B 組台積電範圍由共同任務A fab_bounds.json 決定（勿用固定行政區清單）：Ed 11-03 修訂＝**廠區中心質心為圓心、半徑 3km 圓**（該市 key 值可能是 list，逐筆廠區各取圓；圓外不量距、不列）。旧 corners_km3 四角框制已廢止。
- 嘉義實戰五坑：① 兩字區名（東區/西區）—租盤 regex 必須用 `市([^市縣]{1,9}?區)` 勿假設≥3字（此 bug 曾令租盤池只剩1區）；② 591 掛零的縣市（嘉義市/縣 2026-11 實測 0 件，但 lvr 實價租賃仍有 3123 件）→ 供給行 591=0 屬事實，出租改以 lvr 租賃成交支撐；③ 電梯大樓缺中位數/同型成交 → 與華廈雙向放寬比對＋中位數回退鏈 區|型→市|型→電梯補華廈→跨市同型→15；④ 同一物件多中介廣告：去重用 (區,'C',建案名)+(區,'A',地址) 雙鍵取交集，無建案名透天靠地址併掉；⑤ 無建案名時 community 落帳 title（廣告字+電話尾段+emoji）→ 報表顯示層清 emoji 區段 + 09 開頭電話尾串。
- B 檔每台積電近距標的必須帶距離（總覽行＋物件區塊各一行）；跨城市移植 report 腳本時距離渲染最易漏，交付前驗收 grep 要用『距』（實際格式有 距14廠/距AP7 等多種，grep『距離』會假通過）。
- 鄉村區本區近24月常無同型實價成交：比對不足 3 件時以全市同型最近案件補足（面積相容照套，地址自帶鄰區名），供給行仍列本區 0 屬事實。

## 591 詳情頁 innerText 解析陷阱（逐件驗證）
- **SSR 規格表「標籤：值」是隔字渲染**：值的每個字各佔一行（「公寓」拆成 公∕寓 兩片段），且標籤正则吃掉 `</` 後值片段以標籤中段（`div>`）起頭——去標籤後必須把相鄰**單字片段併字**（遇首個多字片段即值；值首為單字時續併至長度上限約 4 字）再取，直接取第一段只會拿到一個字。格局欄正典落點＝SSR label:value 的 廳房數量（X房X廳）∕衛浴數量∕型態∕裝潢程度 ＋ ld+json `additionalProperty`（建物形態∕格局）——列表池∕列表 API 沒有格局欄，凡格局條件一律詳情頁補齊，勿假設列表有。
- **詳情補齊輪的雙存鐵律**：每件 raw HTML 整頁 gzip 落 raw 層＋解析欄位**全欄直通** payload（含本次沒選的欄），404 也記 not_found 列——只留選定欄＝違反鐵律，且斷點續抓無法跳過死件。
- 「總價…萬」正則會命中下方**推薦案**區塊（同頁相似案的 598/898/1188 萬等），主標價格全錯。正典：總價用**列表頁價**（池 price）；屋齡/權狀坪用規格表 pattern（`([0-9.]+)\s*年[\s\S]{0,3}屋齡`、`([0-9.]+)\s*坪[\s\S]{0,12}權狀坪數`，規格表在推薦案前，首命中即主標）。
- 交叉驗證：主標價 ÷ 權狀坪 ≈ 頁面單價萬/坪 → 該筆可信。
- 同標的多仲介複掛常見，**地址字串鍵去重必漏**——不同仲介登錄的門牌有無、巷號、屋齡±2年、持分欄有無皆可不同。正典去重鍵＝**實體特徵**：同價格＋同權狀坪±0.15＋同樓層＋同屋齡＋同路段（忽略巷弄/門牌差異）；同實體僅留最早掛牌（posttime）一件，其餘作廢。同價同路段群組≠同實體（同路多單是常態），不可只靠價＋路名合併。**跨章節也要比對**：同實體常以另一登錄姿態（如「未列持分」版）滑入查證/其他章節，各附錄章節交付前一律對主清單跑同鍵比對剔除。
- **透天詳情頁『坪數說明』欄含 主建物/附屬建物/土地 三項實登坪數**——土地坪數是估值分母的正典來源，但只在 JS 渲染文字裡（curl 的 `hid_area`＝權狀建物坪，無土地坪）；需土地坪數時用 browser innerText 抓該欄（先導航同域、切 `相似|推薦` 前），並建議用戶調第二類謄本覆核。

## 建物形態與樓層複查（Ed 11-06 定案，3D 透天誤標事故）
- **591『建物形態』欄不可直接採信**：仲介常把電梯大樓/華廈掛成「透天厝」（實測 14 件透天池 6 件誤標）。凡以建物形態圈選的報告（透天類等），交付前必逐件查**樓層欄位**：`總樓層 >5 且標的僅佔一層（如 3F/15F）→ 非透天，剔除`；合法透天表現＝`整棟/nF`、`1F~nF/nF`（新版也簡寫成 `nF/nF`＝滿棟，勿誤讀為單層）。
- 樓層欄位是 JS 渲染（curl 取不到），用 browser iframe innerText：先導航到 sale.591 同域（about:blank 下同域 relative src 會失效回傳 None），regex 先切 `相似|推薦` 之前再取首命中『樓層 …』；渲染失敗以列表頁/BFF `floor` 欄交叉佐證。
- **報告項目名稱一律以掛牌主題呈列（Ed 11-06 定名、11-13 升級為固定欄位）**：每項第一欄＝完整 591 掛牌代碼，緊接「主題＝掛牌頁標題（list title）」，勿用 community_name（連結點进去看到的是掛牌標題，用建名會造成『項目與連結內容不相符』；建名另列『社区名稱』保留）。清洗＝雙重 html.unescape＋emoji/電話尾串 regex。
- 掛牌資料本身會被仲介事後更正（形態/價格/下架）：交付後的報告被質疑時先 curl 詳情頁重驗，而非自證；下架件（『頁面不存在』10KB 頁）剔除＋編號永久作廢＋候補遞補，舊編號不得 reuse（3A/3D 同一紀律）。
- **格局（房數）覆核——『公寓』類報告必做**：建物形態欄＋掛牌標題不可採信（套房/1房掛『公寓』極常見）。正典＝BFF 詳情 `bff-house.591.com.tw/v1/web/sale/detail?id=<houseid>`（params 只需 id；資料走 `info`/`ware` 節點）讀 `Layout` 與 `room_num`；<2 房＝套房剔除，591 未登格局者進查證章勿臆斷。**BFF detail 覆核整套口徑**（批量章節覆核正典）：在售判定＝`status in (None, 0)`（預設 status==1 才有效會整池誤判「上架狀態異常」）；文案/地址/車位在 `ware`/`remark`/`CarPlace` 節點；pin 座標在 `location.lat/lng`（無 `positionRound` 欄——靠猜欄名會整批靜默回 nopin，探未知欄位先對一件已知活件遞迴 walk key 定位再寫迴圈）；`areaTips.mainarea/subarea/pubarea.value`＝主建/附建/公設登記坪（未限流時公設比最快來源＝pubarea÷權狀坪）。法拍/查封關鍵字只掃 title＋waddr，或 remark 明確「已查封/法院查封/查封中」——寬 regex 掃 remark/內文會大量誤收正常刊登（仲介慣寫「法院清償」「非法院案件」之類）；電梯判定＝形態為電梯大樓/華廈/大樓 或 文案含「電梯」且無「無電梯」字样，形態欄掛「公寓」者文案無電梯訊號即剔。
- **換新掛牌（同一物件、新 591 id）不是下架**：用戶指稱同一標的時以**物理鍵**驗證——地址（同巷弄）＋樓層（如 2F/5F）＋格局＋權狀坪±0.15；**價格變化不否證同實體**（換掛常順手降價，降價本身就是重掛訊號不是反證，勿用「地址＋價格＋格局」三項比對）。通過後更新 URL/title/id、**原報告編號與排序保留**，並註記「曾以舊代碼掛牌、降價重掛」；新掛牌頁可能多出實登欄位（土地坪數/建材/增建），估值與欄位要重抓。估值類工作流見 tw-property-valuation。
- **在售與否的欄位級判定（BFF detail `ware` 節點）**：在售＝`status==2` 且 `closed==0` 且 `sale_end`（epoch）未過；`data:null`／`{"code":0,"message":"請求有錯誤"}`＝id 不存在的典型回應，須再經瀏覽器存活覆核才可斷下架。舊 id 查無＋新 id 物理鍵命中＝重掛，不得答「已成交」（成交無公開欄位，只能以「仍在售中／已下架」陳述）。

## 公寓類三軌交付與逐件對照（Ed 定案）
- **三軌交付**：主清單（土地持分已登＋無產權疑慮字眼＋格局≥2房＋pin誠實）／查證章（未登持分且查無法拍、或無格局登記——標『持分未登、已查證』供參考，購前須調實登/地籍）／法拍進行中章（查證屬法拍、仍在拍程序且產權**全部**者另章說明；已拍定/撤回/持分件進附錄作廢）。排除件一律入附錄附原因、編號作廢。
- **加件類請求（『某區域再多 N 件相對便宜的』）**：順延該區域既存便宜排名逐件覆核後加列；合格供給不足額就如實回報幾件是幾件，絕不收違規則物件湊數。被排除的每個候補要附具體原因（格局 1房／開放式無法確認≥2房、標題自註持分、疑似同實體複掛、已被用戶排除件不回收）；覆核前照例全鏈重掃＋詳情頁存活驗證，勿憑舊池直接遞補。
- **未登土地持分件勿直接進主清單**：逐件 Google『地址＋法拍屋』案件級查證——hit 須同路段＋巷號命中才算案件級（行政區索引頁丟棄）；同大路碰撞面過寬勿採。在售法拍 API 只涵蓋『待拍』，已拍定/結案查不到，需 SERP 外部佐證。法拍進行中章要與任務二交互比對時，比對池用全量在售清單＋多邊形判定必帶 positive control——完整規則見 tw-auction-property-scan『法拍清單×正常銷售區域報告的交互比對』。
- **pin 誠實性覆核**：登記地址 geocode 與 591 地圖 pin 距離 >2km 者，以地址重圈區域決定去留（地址外＝pin 偽裝，剔除）；定位不到 geocode 者不排除、標定位層級。假 pin 是圈選類報告的慣常假陽性來源。
- **地址重判定只適用於含巷／弄／號的地址**：掛牌地址僅到路名／路段時，門牌級 geocode 必落在段內隨機點、與 pin 差動可達數 km——此時以詳情地圖 pin 為準（先以掛牌標題的地標錨點交叉驗證 pin 合理性，如『XX站共構』），絕不用該路級重判定改判區域歸屬（實害：路段級地址誤落 pin 3.1km 外，把中山區物件錯歸大安座標區、錯入圈選）。反向同理：只有完整巷弄 geocode 命中且標題地標錨點與 pin 矛盾者才判假 pin。
- **小坪數分類（Ed 11-11/11-12 兩度改版，取代舊「小公寓獨立章」制）**：無電梯公寓權狀 <18 坪＝直接排除（編號作廢、入附錄註原因）；小面積市場改由**電梯章**承接＝電梯華廈／電梯大樓／電梯公寓、權狀 >15 坪（無上限）、≥2房、總價上限與主章同、獨立成章單獨分帶；≤15 坪電梯件同排除。小面積件持有土地 <3 坪仍剔除（土地分母失真、每坪土地價無意義）；未登持分者無 td 不治此罪，留原章標待查。
- **每件**標的都附 3 筆附近 2km 相似實價登錄＋3 筆相似租賃**單筆案例**（非只每帶前30、非只列中位數）：實價＝ToEstate MCP `get_comparable_transactions`（radius 2000 起，<3 筆依序放寬 3000/4000，仍不足如實列 N 筆）；租賃＝`check_rent` 回傳的 **`comps` 欄即單筆實登租約清單**（date/address_norm/floor/rent/area_ping/rooms halls/building_type/dist_m），`stats` 僅作中位輔助——只抓 stats 會丟掉全部案例級資料。MCP 呼叫正典＝curl POST `https://toestate.tw/mcp`，header `Accept: application/json, text/event-stream`，body 為 JSON-RPC `tools/call`，回應是 SSE——逐行取 `data:` 前綴行 json.loads，再取 `result.content[0].text` 才是要的 JSON；`tools/list` 同法可列全工具。批量逐件跑每呼叫 sleep 0.5–0.6s，每 15–25 件 flush 結果檔（增量可續跑）。
- **跨仲介複掛必用物理鍵去重（5B 同件重複交件事故）**：僅靠「建名/地址字串+樓層+價格+權狀」key 會漏——同實體跨仲介時建名有無/門牌有無/權狀±0.01 全不同。正典鍵：同價＋權狀±0.2＋同樓層＋(路段去門牌相同 或 pin<200m)；交付後被點名查重時必對全表跑 pairwise（同價+qz±0.2+pin<200m）再成對驗證；同建案預售不同樓層（A3-2F/3F）為不同實體勿併。下架判定：桌面頁『房源已下架』文案為準、BFF detail price 空=查無；len=9 等超短回應可能是限流須重試。同件原掛下架但有活頁複掛→編號保留、連結換活頁（同件改代碼不算下架）。
- **unit 口徑跨層必驗（5B 每坪單價事故）→ 已流程化：正典機制＝`~/.hermes/scripts/unit_guard.py`，所有渲染/分帶腳本必接**：`unit_yuan(v)` 自動辨識尺度（<1000→萬/坪×10000；>=10萬→元/坪直通；1000~10萬模糊地帶 raise 拒渲染）、`unit_wan(v)` 統一萬尺度供分帶 gap（3 萬/坪）、`selfcheck_units(items)` 渲染前逐件硬斷言 5萬~300萬 元/坪、不過即中止出報（錯誤只能爆不得默默出厂）。同層同名欄位可能不同尺度（5A unit=元/坪、5B=萬/坪），禁凭欄位名推尺度；Band 數異常偏少＝同 bug 訊號。負向測試範本 ~/Task5B/scripts/t5b/test_unit_guard.py。
- **PDF 章節驗收切窗用完整標題字串**（如『第二章｜法拍進行中』）：附註說明文字也會提到章名，短字串 `find('第二章')` 把切窗切錯→主清單區變空→誤判『保留件消失』的假 FAIL；banned 清單只放應剔除 id，保留件不得列進去。凡進 reportlab Paragraph 的正文（含章標題、內嵌標記如『<18坪』）一律先 esc `<`→`&lt;`——未逃脫的 `<` 被當標籤吞字，驗證端文字抽取即假 FAIL（詳見 pdf 技能 Pitfalls）。
- **驗證腳本零硬編碼**：驗證器的 PDF 檔名與各章計數一律動態取自產生器所讀的同一批 json（檔名 glob by 當前 len(main)、章計數由 small 旗標現算）——寫死上一版件數/檔名，重掃重建版一跑必假 FAIL。**區塊計數禁以標記字串在全文的出現次數為準**（說明欄、口徑段也含同樣字詞→計數膨脹誤判），正典＝逐標的查其 `代碼-<id>` 標題在抽取文字中出現，覆蓋數≧預期才算過（預期集必須＝實際渲染子集：僅入附錄的條目不帶章標示、勿計入目標；樓層解析要能吃『3F/4F』『3/11樓』全形態，regex 漏一種就整批誤報缺標示）。pypdf 抽取 `≥` 等比較符會吐控制字元（如 `\x0018`），斷言章標題禁以 `≥N 坪` 字面匹配，改用不含比較符的短語或 `代碼-<id>` 行匹配。**數值斷言的 regex 必須容許字距**：reportlab 換行＋pypdf 抽取會在「每坪 1,155,000 元」之類字串中插入空白，`grep -a "每坪 [0-9,]* 元/坪"` 回 0 不代表內容缺失（假 FAIL，且 grep 對抽取檔常報 binary matches）——正則寫 `每坪\s*[\d,]+\s*元`、以 Python 文字模式讀檔比對，再對抽出值做尺度斷言（如單價 5萬~300萬 元/坪 全量 min/max）。組合物件清單時 story 只能 `append` 單個段落/區塊物件，勿 `story += item_block(...)`——區塊常是單一 KeepTogether 物件，`+=` 直接 TypeError 中斷整份 build；要把 item_block 輸出攤平進段落清單時先拆 `getattr(blk, '_content', None) or [blk]`。
- **SERP 案件級查證未命中但同街有已知產權瑕疵案（地上權/持分等其他物件）**：不聯想排除本標的，改為報告加註警示（『該街一帶購置前調閱土地登記謄本確認產權型別』）；同路不同巷的法拍案件永不計入命中。

## 已交付任務的條件式子任務（『任務X 的子任務 X-N，條件…』類型）
- 子任務＝在**已交付版清單＋全量掃描池**上篩選，不重掃全站；口徑、渲染器、每件對照欄（附近實價 3 筆＋租賃＋都更查核＋591 連結）全部沿用母任務。實作正典＝新腳本 `exec()` 母任務 pdf 腳本的前綴（切在 `story =` 賦值之前）取得 item_block/樣式/資料載入，再自建 story——勿重寫物件區塊，重寫必與母任務格式漂移。交付形式預設＝母任務同規格完整 PDF，不是純文字摘要。
- 標題關鍵詞類子任務：關鍵詞採**寬字**（『採光』而非『採光佳』，涵蓋採光佳/三面採光/邊間採光/採光二房等變體）；命中但不符其他條件的件另存備查並在回報中報數，供用戶決定是否放寬。
- 列表端沒有的欄位做條件（公設比等）：**591 列表池與詳情 SSR/curl 都無公設比欄**，BFF detail 的 `areaTips.pubarea` 可直取但常整日限流（回空 data/空 keys，當日剛跑過全量列表掃描時必然）——正解不是退避硬撑 BFF，而是**渲染頁 innerText 逐件抓**：`goto_url('https://sale.591.com.tw/home/house/detail/2/<id>.html')`＋sleep 2-3s＋`js("document.body.innerText")`，regex `共用部分\s*[:：]\s*([\d.]+)\s*坪`（同區另有 主建物/附屬建物），**公設比＝掛牌頁登記「共用部分」坪 ÷ 權狀坪**，直接讀登記值、勿以 權狀−主建物−附屬 回推。批量紀律：每個 browser_exec 呼叫 ≤40 件、迴圈內設時間預算（超 ~235 秒即 break）、逐件 try/except、輸出 append 到 jsonl＋done-id 集合自動 skip——連線斷（conn lost）就再叫一次同一腳本，狀態在檔中續跑；browser scratch 目錄被 prune（`_stdout_get` 缺）→ `mkdir -p` 錯誤訊息里的目錄名即恢復。**掛牌頁未登「共用部分」規格是真實現象**（實測約 1/4 的電梯件無此欄，多為法拍挂牌/特殊刊登），非抓取失敗——重試一次仍無即定性，勿無限重跑。**缺值行不判定**：「公設比 ≤N%」这类上限條件要求正面證明——未登規格的件不得當成符合或排除，另章附錄逐件標『掛牌頁未登規格、無法證明』。

## 交付報告 TXT 骨架（Ed 01-01 指定 1127A 檔為正典範本：「只能更精細，不能比這個資訊少」；01-01 因發 markdown 表格版被退兩次）
- **房地產清單報告一律純文字 TXT 條目式，禁 markdown 管線表格/標題符號**（Ed 11-01 已立「手機閱讀、不用 markdown」）。範本＝1127A 交付檔＋1231A 交付檔（Ed 傳閱副本存 `~/.hermes/cache/documents/doc_598d01ad312e_*.txt`）。
- 檔名：`任務####_範圍_口徑_YYYY-MM-DD.txt`。骨架順序固定：
  1. 標題行 `任務####｜範圍＋口徑摘要｜日期`
  2. `中心：…（定位方法＋座標）；口徑細項…`／`來源：…`（逐源實名）
  3. `【與上期比較】`新增/調價/降入待查證/下架或範圍外四類逐行——比對必以掛牌代碼↔掛牌代碼，禁地址或價格猜配；上期入冊、本期落入待查證池者單列「降入待查證」，禁計入下架；本期首度全量掃描的來源整批標「首度全量掃描」，其件不逐件計入新增（首期標「首期，登記名冊已建立，下期起雙向 diff」並落名冊 json）
  4. `【下架與重掛追蹤】`（採登記制後）
  5. `【統計】`總件數、分區「區：N件｜總價中位｜單價中位」＋實價對照行（含掛牌/實登中位比）
  6. `═══ 第N節 口徑（範圍） ═══` ＋ `一、二、…`小節＝來源別/類別（N 件，依距離排序）
  7. 實價登錄對照節（每件一行含案號）
  8. `═══ 附錄 ═══`：無pin/無校準源/下架件全刊登清單/被排除件逐件原因——**任何排除或待確認件都進正文候補節或附錄，禁靜默丟棄**（Ed 01-01 四令：距離或金額已滿足的必列入，其餘歸候補類別＋註明待補資料）
- 每件一行、欄位以｜分隔、缺欄留空不刪欄：售＝`總價萬｜坪｜每坪X萬｜樓層｜屋齡｜距中心Xm｜地址｜591售:完整掛牌代碼｜https://sale.591.com.tw/home/house/detail/2/{id}.html`；租＝`X元/月｜坪｜每坪｜型態·樓層｜距中心｜地址｜591租:代碼｜https://rent.591.com.tw/{id}`；信義＝`https://www.sinyi.com.tw/buy/house/{代號}`；實價＝`日期｜價格｜坪｜每坪｜型態｜距中心｜地址｜案號…`
- 品質註記直接寫進該行：距離由估计者 `距中心~Xm(估計)`＋`（距離/座標待確認）`；單校準源通過標 `（座標待確認：僅門牌帶／僅OSM）`；缺欄 `（待補：總價/座標/形態…）`。1127A 範本每行另有掛牌標題欄，新報告「只能更精細」→標題欄照留。
- 交付＝TG 檔（tgwrap/MEDIA）＋GitHub blob 完整連結；先跑自驗（占位符『?』計數＝0、距離單調性、各節件數對帳）再發。

## 報告條目編號與排序（Ed 11-13 定案，往後 591 類報告預設）
- **編號制**：買賣/出租標的＝**591 完整掛牌代碼**（例 20993725）作條目主編號，**禁用報告流水號（6A-xxx／R1／T7 類）**；實價登錄成交件＝內政部案號「季度-地段編號」作編號。591 代碼本身即永久識別號，天然符合 Ed 的永久編號紀律；換代碼重掛就顯示新代碼＋註記舊代碼。舊流水號報告不追溯，僅 Ed 指名改版時整套換製（換製時驗證器同步改查代碼行，殘留舊流水號計數必須＝0）。
- **格式模板＝資訊密度下限，不是口徑來源**（Ed 定調「後續報告參考此格式，只能更精細、不能比這個資訊少」）：Ed 指定某份已交付報告為格式基準時，先逐欄列出範本的欄位與每件級對照欄，新報告逐項對帳「至少不少於範本欄集合」——可加欄不可減欄。**範本檔案自帶的半徑/價格帶/區域屬該舊任務的口徑，不得沿用**（1km 範本 ≠ 新任務 1km），範圍一律以當次需求為準。
- **排序預設＝與中心/目標的直線距離近→遠**（除非 Ed 指定其他鍵）；帶章節分節的清單每節各自從最近重排。
- **加列主題免重抓**：要補掛牌主題/標題時，全量掃描原始池已存 title（sale jsonl 以 houseid、rent jsonl 以 id）——渲染層讀原始池建 map 按 id join，只对不在池的件（如重掛補列中心件）從 sidecar/瀏覽器補；動「加標題」類需求前先查池，勿重抓全站。**多池 join 的覆蓋方向＝後載入者贏，與 first-seen-wins 聯集去重相反**：dict join 時舊池先讀、新快照池後讀，新標題/新價才壓過舊值——複製舊腳本改池順序時最容易接錯這層，交付前抽查 1–2 個有改題的 id 驗證渲染的是新標題。
- **距離排序驗收**：以全行 `代碼…距 X km` 配对做單調性檢查；分節交界（A 節尾 3.0km→B 節首 0km）必出現一次預期逆序對，不算 FAIL；跨頁斷行會掉行，只可用全行配對做判定、掉行數另與章內件數對帳。

## 土地掛牌權利性質必查（Ed 11-07 指正，3E 事故）
- 土地清單按單價排序後，最低端幾乎必混入：國有財產署土地（非私有）、權利地轉讓／使用權／頂讓（僅使用權利）、加工出口區地上權（無土地所有權）、道路用地僅供容積移轉——僅靠標題排「持分/共有」不足，標題與描述必掃 `國有|財產局|權利地|地上權|容積移轉|使用權|頂讓|承租|繳地租|持分|共有權|應有部分|部分產權`＋**分數產權樣式**（「賣1/2產權」式：分數 regex 前後加非數字/非斜線界線 `(?<![\d/])\d\s*/\s*\d(?![\d/])`，免誤抓日期與電話）。被指正剔除的編號一律作廢＋報告列剔除原因＋以次低單價私有完整所有權件遞補。
- 「出口區/園區」標題≠區內國有地：可能是鄰近私有地（實測 20824819＝新生段商三私有、20222053＝仁愛段民有乙種工業區），讀詳情頁說明「鄰近」vs「區內」再定性，勿誤殺；單價異常低的私有地另查袋地（無臨路）、無水電、協購通行權等減分因素並加註。
- 同一地段常有多仲介以同價同坪數複掛同段不同地號（實測 6 件 4,888萬/88.33 坪），單價榜去重僅留 1 件。
- 詳情頁所有權性質欄 curl 抓不到且 regex 解碼 description 易亂碼（utf-8→unicode_escape 雙重解碼失敗），用 browser_exec innerText 判讀。

## Workflow
1. Pick site by need: 房屋比價 → 屋比/信義 (web_extract, cheapest) → 591 (volume); 土地 → land.591 → House-Info → yes319; 成交價 → lvr.land.moi.gov.tw + land.591 map real-price.
2. Build filtered URL (city/區/價格 params in URL where supported), scrape via web_extract first, browser only if JS-rendered.
3. Cross-check listing prices against 實價登錄 before ranking for Ed.
4. Deliverable: 任務二(法拍) files go to `~/purchase/`; 任務三(正常銷售, Ed 2026-10-28) goes to `~/HousePurchase/正常銷售房屋|土地-<市>-<date>.md` — per district 總價最低前10 + 每坪單價最低前10 tables, source 591, manual run only (no cron). A cached site inventory exists at `~/purchase/房仲網站可搜尋清單-2026-10-28.txt` — regenerate if sites changed. 掃描＋報告產生器正典見 §591 BFF JSON API（house_scan_1103.py / house_report_1103.py）；舊 2026-10-30 報告檔的「每坪單價最低前10」數據列與表頭欄序相反（總價↔權狀坪對調）——解析舊檔用數值三元組解法，新產生器已修正。

## 台積電廠區周邊分析 on existing scan 檔 (任務二/三 deliverables)
Re-rank already-produced scan files by distance to fab anchors + 折價 vs 區實價中位 (Ed asks this repeatedly; 5km for 正常銷售, 15km was used for 法拍 — ask/inherit the radius from the request).
- **距離標準（Ed 10-31 定案）：一律用物件實際座標計算，禁止行政區中心近似。** 座標源＝591 詳情頁 HTML 內嵌 `"latitude":22.71...,"longitude":120.29...`（地圖釘，curl 直接可取，~0.5s/頁 勿快取撞站；反地址偏移約 50–300m，報告註明）。無座標的物件不進距離圈選組，或退回地段編碼並標記。
- 廠區錨點用**實際廠址**（非园区中心）：14廠＝台南市善化區南科北路一段1號（登記地址）；18廠＝安定區北園一路1號一带（18A/18B 跨安定・善化，3nm/5nm）；22廠＝高雄楠梓 後壁・宏南里園區北路1號 (22.7105,120.3110、原高煉廠區)——舊值 22.7283,120.3262 是舊園區質心、非22廠所在，舊園區工業路側同名POI（台積光電科技等）是用戶核對距離時的陷阱端點；Google Maps 驗證程序見 tw-auction-property-scan 技能的 fab-distance-verification 參考檔。善化・安定本來就有台積電廠（14廠廠籍在善化）——善化物件距離近是合理結果，不是 bug，向 Ed 解释時引用此點。
- 工具鏈：`~/.hermes/cache/scratch/tsmc5/fetch_coords.py`（批量抓座標→coords.json，每25筆 flush）＋ `rebuild.py`（重算+重產報告），可範本化到其他城市/半徑。土地詳情頁 land.591.com.tw/sale/<id> 同樣內嵌 lat/lng，同 recipe。
- **任務三 TSMC 5km 類規格（Ed 11-01）**：≤5km 為**單獨一類**，不限房屋/土地型態（土地全類型可入選）；房屋優取電梯大樓/華廈/透天（公寓只在不足時補）；交付 **10 個標的物**（房+土混合）；每筆必列距最近台積電廠的**直線距離＋廠名**。輸出 `~/HousePurchase/台積電5公里-台南高雄-標的10-<date>.md`。
- each row must show distance **and which fab** is nearest — Ed explicitly requires the fab name in the table, not just km. Steps: parse scan 檔 → 座標 → per-district 實價中位 → group A ≤ radius, group B total-price cap + 開價≤中位×0.85, types 電梯大樓/華廈/透天厝 only. Ambiguous unit wording (e.g. 「單價低於1500萬」) — interpret as 總價 and state the interpretation in the report.
- **Never trust scan-檔 table headers**: the 單價排行表 column order differs per city file (one is 單價|權狀坪|總價 despite its header, the other 總價|單價|權狀坪). Solve the triple (總價,單價,坪) from the three numeric columns by 單價×坪≈總價 (±8%, 單價 2–150萬, 坪 3–200); if >1 permutation fits (they can be interchangeable) or none fits, skip the row — the 總價排行表 pass already captured most URLs, key items by URL and let 總價表 rows win.
- Per-district 實價中位 (萬/坪, n≥20, filter 2–200): 台南 from `~/.hermes/cache/lvr/lvr_tn.pkl` H_list (`_dist`,`_unit`,`_date`, use ≥ target year); 高雄 has no persistent pkl — rebuild from quarterly `~/.hermes/cache/lvr/csv/<q>/e_lvr_land_a.csv` (MOI city letter prefixes: a=台南, e=高雄; zips kept in `cache/lvr/zip/`). Compute u=(總價−車位總價)/((建物移轉−車位移轉)㎡)×3.3057855/10000, rows 交易標的 starts with 房地.
- Non-building rows (土地/車位, empty 類型) slip into 房屋 scan 檔 cheap tables with absurd 單價 — filter 類型 to the 5 building types at parse time or they top every 單價 sort.

## 任務四：目標地點為中心的捷運可達房屋 (≤30分)
Pipeline + Google Maps 實查教訓 (Photon lang 陷阱、transit 面板逐行解析、U+200E 剝除、誤解析守門): `references/mrt-target-scan.md`. Output `~/HousePurchase/捷運可達房屋-<市><目標>-<date>.md`.

### 最近捷運站直線距離欄 ＆ 互動地圖交付（清單報告類需求）
- 報表加「最近捷運站」欄：站座標正典檔 `~/CommonTasks/mrt/mrt_stations.csv`（北捷 113 站 WGS84，OSM 驗證過；來源與重建法見 `references/mrt-station-distance-map.md`），物件用實際 latlng、平面近似取最近站，報告必標「直線距離，非步行路線距離」。
- **掛牌文案的『站距 X 公尺』宣稱一律以上述正典檔重算覆核**（實測行銷 265m 實際直線 900m+）；查站座標禁改走 OSM/維基搜尋——POI 常命中同名學校/建築等非車站設施，錯基準比缺基準更壞。
- 「標在 Google Map、點開展開細節」正典＝**Leaflet 互動 HTML ＋ KML（My Maps 匯入）兩檔並行**＋每件 `google.com/maps?q=lat,lng` 深連結（一般 Google Maps 不能直接匯入 KML，只給 KML 不夠）；產生器範本 `~/Task5/scripts/t5a/t5a3_map.py`，模板 `\%` 格式化坑與驗收法見同 reference。
- 「全站掃 × 距站直線 ≤N 公尺 × 關鍵詞/樓層條件」全量圈選類（如四樓頂加公寓 ≤800m）＝管線與站點 scope 處理見 `references/metro-proximity-scan.md`（詳情頁 `remark`＝賣方文案正源、站點檔沿用正典勿重建、pin 對巷弄 centroid 稽核、座標鍵去重）。
- **KML 分類＋每坪單價排行輸出需求**（「銷售與出租各分一個 kml，每筆含每坪單價及排行」類）：分類各出一檔；每筆 Placemark name＝`#排名 每坪｜總價｜地址`、description CDATA 放全欄位；每坪單價＝總價萬÷權狀坪、排行跨來源同池 1＝最低；圖釘 1-10 名編號 `paddle/{n}.png`、其餘綠/黃/紅＝前中後 1/3，另加中心點。**座標 join 最大坑＝任務目錄 pin 檔只存部分筆（fetch 從舊池種子載入再增量），必把 Task5 種子池（t5a4/pin_cache、sy_detail_v2、t5a4c/rent3k_pins、geo3k_cache——後者含大量 [null,null] 要擋）一併 setdefault 併入，否則大批誤判無座標**；KML 筆數必等於報告節件數，交付前验 xml parse＋排名 1..N 無重複。範本 `~/Task1127A/scripts/kml1127a.py`（已接 pipeline1127a.sh 逐檔 MEDIA: 發群），全細節 `references/kml-output.md`。

## 獲利標的×實價登錄比較 report (Ed spec, v3 2026-10-29)
Output `~/HousePurchase/<市>-獲利標的-實價登錄比較-<date>.md`. v3 rules: 房屋開價≤2000萬且**限電梯大樓/華廈/透天厝（公寓排除）**, 屋齡≥40 flagged; 土地≤1500萬 split into **建地 5 筆 (B) + 其他土地 農/林/山坡 5 筆 (O) as separate tables** (ltype() from title: 山坡>林>農; 林地 pure listings <10 per city — say so). 實價對照 must be **same 使用分區**: B targets match deals where 都市土地使用分區/非都市土地使用編定 matches 住|商|建築用地, O targets match 農|林|牧|養殖 (fields exist in lvr land rows). 附近重要設施欄: 4 nearest of fixed 17-facility set with 直線km. 租金參考欄 + 5km招租量欄 per 房屋 row (see below).
Pipeline (scripts in `~/.hermes/cache/lvr/`, data in `~/.hermes/cache/scratch/`): `select3.py` (v3 selection, per-group district medians, ≤2-3/district) → `geo6.py` (targets+facilities geocode; reuse ks_geo_v2.json fac2) → `rent3.py` (rent refs + supply) → `compare3.py` (3-table report). Older v2: select2/geo2/geo5/compare2.
Geocode strategy: Nominatim bounded=1+viewbox is accurate but ~3s/road; **Photon (photon.komoot.io/api/?q=&lat=22.7&lon=120.3) is ~1s/road but NOT bounded — always reject results outside Kaohsiung bbox 22.4-23.2/119.9-120.95**. Photon can mis-match district names (燕巢區 resolved to wrong point) — **always geocode 區 with the city-prefixed full name (`高雄市X區`) and cache keyed by (city, district), never the bare district name**: same names exist in both 台南/高雄 (鹽埕區) and collide with PRC places (安定區→甘肅定西), silently poisoning shared geo caches; sanity-drop any computed distance >100km as a bad geocode. Merge A(Nominatim)+B(Photon) files with A priority. NEVER run two workers sharing geo_cache.json (last writer wins, silently drops other's entries) — patch final ks_geo_*.json directly instead. Title road regex must validate (garbage like 「非都市土地沒有臨路」 matches 2-6字+路).
House match: same district + road-substring in 土地位置建物門牌 + 面積±40% + 屋齡±15; land: same district + 段名 + 面積±60% + 分區 filter above. lvr_ks.pkl = (H_list,L_list) + _dist/_date/_road/_ping/_unit/_yr (建成西元年, 屋齡=2026-_yr; 全形數字 normalize). Land geocodes often fall back to district centroid — facility km and 5km supply for those rows approximate, say so. PITFALL: never name a script in the pipeline dir `inspect.py` (shadows stdlib, pickle executes it).

## 任務3A：40 參考標的×實價×出租 全對照 (Ed spec, 2026-11-01)
每市 40 間＝獲利空間前 30（比率最低）＋台積電近距組 B（Ed 11-03 修訂：只收 fab_bounds.json 各廠**中心為圓心、半徑3km 圓**內（取代 ±3km 四角矩形框），圓內不足如實列全部，不用 5km/放寬制；A 組不受影響），每間附 ①2021後同區同性質實價買賣 3 筆（按與標的直線距離排名）②附近 591 在租盤供給量＋最接近 3 個出租案件（租金總額/坪數/每坪租金/推算報酬率）。輸出（Ed 11-01 v3 改版）**每市兩檔、純文字 .txt（Ed 11-01 指定：不用 markdown，手機閱讀）**：`~/HousePurchase/任務3A-<市>-台積電近距-<date>.txt`（B 組 BS/BC）＋`任務3A-<市>-獲利空間-<date>.txt`（A 組 30）；全項目清單、禁表格／禁 markdown 符號（#、**），標題用【】＋═─分隔線；實價對照每筆附【案號】＋lvr.land.moi.gov.tw 案號查詢入口，出租案件附 `https://rent.591.com.tw/rent-detail-<cid>.html` 原始刊登連結。管線（`~/.hermes/cache/scratch/tsmc5/`，持久副本 ~/Task3/scripts/tsmc5——開工前先從副本還原到 scratch 再跑；door.db 在 /mnt/d/h-data/geo/、lvr pkl 在 cache/lvr＋D碟 lvr-cache 雙份）：`sale_scan.py`→`fetch_coords.py`→`select3a.py`→`select3b.py`(B組限定界定域重選)→`match3a.py`→**`report3a_v3.py`**（现行正典 txt 输出；report3a_v2.py 同格式 markdown 版已汰；全部增量/可重啟；門牌定位庫正典＝tw-auction-property-scan skill scripts/door_geo.py＋資料 /mnt/d/h-data/geo/door.db，scratch 清掉後從該處複製回用）。**案號來源**：lvr pkl 行 dict 有簡體鍵 `编号` ＝實價登錄案號（2021 早年分錄可能空），match3a sale_cands 需輸出 `'no': r.get('编号')`。B 組重選前先把 targets3a.json 還原到含舊 B 組版本再跑 select3b（它只覆寫 tsmc10，profit30 不動）。**總覽與細節區必須迭代同一份篩選＋排序後的清單（report3a_v3.py 教訓，Ed 11-03：BC02 錯置事故）**——總覽按新規則篩選排序後，若細節區仍迭代 RAW 舊清單，編號與物件會整套錯位（用戶照編號查 Google 即被抓包）；細節以 id 對照 RAW 補實價/出租欄，交付前驗「一覽行數＝細節區塊數」且逐編號核對標題物件一致。**呈現紀律（Ed 11-01 定案，Ed 驗收通過）**：報告本體只准出現標的資料、比較數據與檢閱連結，嚴禁任何資料處理／說明性文字——口徑段落（含使用坪 vs 登記坪警告）、來源段、選取/範圍/分類規則說明（如『Ed 指定』『界定域內』）、定位層級標註、≈ 前綴。案號旁的 lvr 連結與 591 連結是檢閱工具要保留，『591 原始刊登：』『檢索：』等連結標籤可留。交付＝TG 首頁四檔 [[as_document]] 附件＋LINE 群組短通知。
**距離口徑（Ed 11-01 改版，全文見 references/doorplate-geocoding.md；六都門牌全量開放下載、「某路段全巷＋每個門牌座標」類任務的資料源與去重紀律見同檔『六都門牌全量開放資料』段——door.db 僅高/南，北市走 data.taipei）**：只有 B 組（近廠組）評估台積電距離，A 組一律不量、表不列距廠欄。**B 組分兩類（Ed 11-01 定案，未來台積電類一律採此分類）**：套房類＝格局 1房（含1房1廳、1房無廳、開放式；is_studio: 匹配 `^1房` 或含「開放」），兩房以上類＝其餘；編號 BS/BC 前綴、各自獨立表＋獨立實價/出租對照段，某類為 0 時如實簡標『（無符合標的）』不提範圍機制（台南套房類實測 0）。所有距離一律用內政部門牌資料庫自建離線 geocoding（禁 Nominatim/Photon 路段級、禁行政區中心）＋OSM 廠區多邊形質心；退化層級內部仍記 km_src，但報告只顯示 km 數值——不加 ≈、不附層級說明（Ed 11-01 定案）；無法定位顯示『同區』。報告格式（表格前空行、總價萬計、實價按距離排序、出租房型優先＋去重、全形/簡體正規化）同見該 reference。
新增教訓：
- rent.591 列表 SSR 有 A/B shell（rent.591 vs market.591 版面）；卡片文字去標籤後租金常寫作 `22,000｜元/月`——regex 要容許 `元/月` 前的豎線；路名 `([一-龥]{1,4}區)-` 必須 {1,4}，用 {2,4} 會把「東區」整區丟光（實測東區 6筆→573筆）。
- **TW 道路地理編碼：Nominatim（q=市+區+路, viewbox, bounded）成功率 ~90%，Photon 只有 ~19%**；一段/二段搜不到時剝段字重搜。巷/弄仍會 miss（~10%），報告以「同路段/同區」標籤降級，勿謊報 km。
- lvr_rent pkl 欄位是 `dist/date/road/ping/rent/type/kind`（已正規化），不是原始 CSV 中文欄名——用 `鄉鎮市區` 查會永遠得 0 筆；近12月視窗取 pkl 內 max(date) 往前 365 天（資料到 115S1）。
- 小坪數標的（使用坪 <15）配實價時登記坪窗口要放寬成 `0.5×~max(1.6×, 32坪)`，否則誤報「無成交」（善化實測 368 筆大樓成交被濾光）。
- **坪數口徑（Ed 11-03 定案，A01 茄萣透天 20.62→68.16 坪事故）**：591 列表頁/API 的坪數是「使用坪數」，**嚴禁**直接用於報告與單價/比率計算。正典＝詳情頁 hidden input `id="hid_area"`（權狀坪數，已扣車位）；流程：`fetch_area.py`（tsmc5，讀 targets3a.json＋cy3a targets 全部 detail URL → `area3a.json` {url:[hid_area,hid_mainarea]}，限速 0.6s，已下架者回「頁面不存在」10KB 頁＝None）→ report3a_v3.py/report_cy.py 載入後覆寫 ping 並重算 unit=price/ping、ratio=unit/med，**獲利空間組必須按新 ratio 重排序**。取不到權狀（下架）保留列表值並在檔尾「※ 已下架」註記。台積電近距定義正典＝廠區中心為圓心 3km 圓（Ed 11-03 定案，四角框作廢）。
- 租售配對 wants 規則：電梯大樓且 <14 坪 → 比對對象取套房類，其餘取整層；同路段優先→同房型→距離→坪數差。
- 替換近似 CJK 變體字（来↔來 等跨日/簡繁同形字）時勿用 sed/patch 手打兩邊字形——輸入可能被歸一成同一碼位，工具回『已套用/無變化』實為靜默 no-op。用 python 顯式碼位 `s.replace(chr(0x6765), chr(0x4F86))`，並以碼位級 `grep -c $'\u6765'` 驗證成品。
- 驗證成品無禁用詞殘留勿用 `grep -l -c`（-l 覆寫 -c，輸出檔名不帶計數，`grep -v ':0'` 篩不掉任何東西造成假乾淨）——用 `grep -l <禁用詞>` 看 exit code（1=乾淨）或逐檔 `grep -c` 全為 0。

## 全池重掃口令（Ed「重新執行各項掃描資料pool」）
先盤點、只重掃該重掃的，不無腦全量重建：
1. **盤點**：`cat ~/.hermes/data/pool_registry.json` ＋逐池 `stat` mtime；對照下表判定。
2. **判定規則**：lvr 季池無新季（`/mnt/d/h-data/lvr-cache/season/` 最新季未變）→ 綁 lvr 的實價/geonear 池**不重建**；點在時間快照池（591 在售/在租）→ 一律重抓；每日排程暫停或超過兩週未更新 → 重跑鏈；門牌源 CSV 為當月版 → 跳過；都更 → 跑 `ur_fresh_watch.sh` 查新公告（靜默＝無變動）；斷電錯過的 02:30 信義排程 → 手動 `run_city.sh <市…>` 補。
3. **併發紀律**：同主機（rent.591/sale.591）的池**串接**一條鏈跑（防同站限流），跨主機線平行（法拍 toaster、信義 sinyi 各自一條 background＋notify pattern）；法拍鏈＝`auction_list_update.py`（5市）後逐市 `for s in rights notice landuse area txn district market; python3 auction_${s}_scan.py $c`。
4. 各鏈 log 落任務目錄（勿只接 stdout），完成後驗 mtime＋件數、寫回 pool_registry 新鮮度，runlog 記 start/end。

## 池沿用閘（Ed 11-07 通用規則，所有新任務開工前必跑）
- 開工前列出每個打算沿用的舊資料池：來源任務、日期、該池經歷的**每一層預篩條件**（比率/排名截斷、行政區白名單、geo 圈選、價格帶、取樣上限）。僅當舊池所有篩選條件都**不嚴於**新任務條件（舊池 ⊇ 新任務族群）才可沿用；凡經過任何排行截斷（`[:N]`）、白名單、地理圈選、靜默失敗丟棄者都不是族群——**禁止沿用**。
- 判定不出「舊池是否 ⊇ 族群」＝不確定＝一律重新掃描搜尋。重掃成本（全市掃描約 10 分＋詳情 30 分）永遠低於交付漏件的返工與信用成本。
- 沿用合法時，報告仍須標註資料池日期與來源任務，並對新任務條件逐條核對一遍再跑。

## 規則改版增量鏈（報告口徑中途變更，勿整條重建）
- 用戶中途改篩選口徑（某章面積範圍/形態條件換掉）＝**新建版本化腳本**（candN→pickN→subN→auditN→selN→pdfN 版本號遞增），不覆寫舊版——舊版是已交付版本，需可覆核可回滾。
- 新池從**原始掃描池聯集**重建再取差量：`newN.json = candN − 已抓det ids`，只抓差量詳情、寫入新分片檔，舊分片不動。改面積上下限前先查舊預篩的上下界——舊池若有 `area<=22` 上限，對「>15 且無上限」新口徑就是漏抓來源（池沿用閘的具體體現）。
- 覆核緩存沿用：BFF 覆核結果以 id 為鍵存 jsonl；新 subN 先剔除已有覆核結果的 id、只覆核新增件；selN 階段把多份覆核 jsonl 合併進同一 aud dict。詳情抓取與覆核是最貴的兩層，緩存沿用把口徑改版從數小時壓到幾分鐘。
- **規則更正通常只給改動的那一維，其餘口徑不豁免**：所有既有standing規則（≥2房、完整產權、在售存活、車位/地上權排除、同實體去重）必須整套重套進新鏈，並在新章口徑段逐條寫明——用戶的條件常分批到位（先改面積範圍，之後才補「也要2房以上」），建章時一次列全整套規則宣告，缺的維度主動問。
- 章節結構類改版（特別放行件獨立成章、章序調整）只動 pdfN 的章節渲染與編號，不動資料；特別放行件在 main 記錄加 `special` 旗標由一般章排除——報告編號照常、不作廢。

### 範圍縮窄類口徑變更（改半徑/樓層這類已有欄位上的過濾）
- 半徑、樓層等變更若底層資料已有該欄位（距離m、樓層字串），**只重組報告層、絕不重抓**：掃描池保持比報告範圍更寬（如池掃 3km、報告濾 1km），範圍再調仍免重掃。用戶說「整理原來報告、不用重新抓資料」就是指這條。
- 報告自帶「與上期增減比較」時，state 檔必帶 scope 標籤（如 `1km_f2-4`）；scope 與上期不同→自動重設基線並在比較段標「新口徑首期，比較自下期起」，且新增/下架/調價明細行一併抑制——只改標題不改明細會整池誤報「新增」。
- 樓層過濾解析器要能吃全形態（`3F/5F`、`4/4`、`n樓`：取首個整數），樓層未知者排除並在方法說明註明；無座標件（距離不可證）同樣排除。
- 縮窄後自驗：regex 抽本節全部「距中心(\d+)m」斷言 max≤半徑、逐列抽樓層斷言全落在白名單，才交付。
- **純篩選條件改版（『重跑，但排除 X 價格帶／N–M 坪範圍』）篩選只套在彙整層（finalN），掃描池保持全量超集不動**——放寬/收緊是一行的事、池可繼續服務其他任務；參考性章節（實價登錄等歷史成交對照）不自行繼承在售/在租篩選，除非指名要求。篩選欄位未登記的行（如權狀坪缺登）**保留＋註記，不得靜默刪除**（未登記≠越界，靜默刪＝假漏件）；中心件/特別放行件先過一遍新篩選再開工——中心件被新篩選排除就停止並回報，不硬做清單。現價以最新快照池優先、舊 detail 快取只補快照沒有的欄位，避免拿過期價套新篩選。

## 半徑圈選「全列」類任務的零預篩紀律（Ed 11-07 定案，3D 漏件事故）
- 「以地標為中心 N-km 全列」類交付，詳情頁抓取佇列**只准用列表頁硬性欄位預篩**（價格帶、形態、屋齡、面積下限），距離圈選一律推到詳情 pin 之後用 haversine 實測終濾。**嚴禁**以預測比率/單價排名截斷詳情佇列（如 `[:95]`）、以行政區白名單圈候選（白名單必漏圓心對側行政區）、以路段質心 geo 成敗決定是否抓詳情（geo 靜默回 None＝無聲消失）。比率、折扣率等預篩只服務「排行」目的的报告，不得複用為半徑類任務的池——跨任務複用池＝把來源任務的取樣偏差級聯成目標任務的遺漏。
- 每階段輸出「輸入數＝輸出數＋排除數」對帳表，每個被排除 id 帶原因碼留檔（audit.json）；定位失敗者**不排除**，進複審清單人工逐件補验；交付報告中這類件仍要進報，獨立「需人工處理」章節逐條附原始掛牌連結交 Ed 自行處理（Ed 01-01 明令）。geo 成功/失敗數必報——失敗不報錯是常態不是例外。
- 交付後被用戶點名「某件為何沒入選」：先驗證該件資格（逐條過篩選規則），再回溯整條漏斗找出它死於哪一層（掃池→佇列預篩→詳情→圈選→去重→樓層），把該層結構缺陷當修，勿只補單件。補件重做時採零預篩全量重掃，重掃版報告註明與舊版差異與根因。
- 零預篩全量重掃正典鏈範本 `~/Task3/scripts/d3r/`：`d3r_cand.py`（列表硬欄位圈候選，含「整棟」樓層訊號補捕誤標透天）→`d3r_fetch.py`（BFF 詳情＋HTML `hid_area` 雙源 100% 抓、失敗留帳可續跑）→`d3r_pick.py`（詳情 pin 終濾＋audit.json 逐 id 排除原因＋複審清單）→`d3r_cases.py`（geo_pool 實價3案/租賃5筆）→`d3r_pdf.py`；換城市/圓心只改常數。

## 池新鮮度與下架偵測（Ed 11-10 定案，任務5A 假下架事故）
- **591 BFF offset 分頁有漂移漏抓**：列表動態重排時單次掃描實測僅收宣稱 total 的 ~82%。**列表掃描缺席≠下架**——單次掃描 diff 判下架會产生大量假下架（實測 26/26 件「下架」主清單件詳情頁全部正常展示）。
- **下架判定正典（桌面詳情頁三態標記，2026-11 實測）**：帶 UA curl `sale.591.com.tw/home/house/detail/2/<id>.html`——正常掛牌 ~230KB 且內含 JSON-LD `"price":`；下架頁 ~12KB 含「物件不存在」（⚠HTTP 仍 200，禁以 status code 判定）；id 從未存在＝僅 ~27 bytes；掛牌已成交＝頁在但無 `"price":`（已售出章）。⚠舊 `m.591.com.tw/v2/sale/<id>` 端點已改回 ~19KB JS shell（在售/下架同內容同尺寸、不含「591售屋網」字樣）——**內容/尺寸**不再是判據，但 **HTTP 終態 status code 仍有效**（跟隨重定向後）：200＝在售、404＝已下架、429/其他＝限流須稍後重試（對已知活件/死件校準後用）；批量存活驗證用它最省。單件「是否還存在」追問仍以桌面頁三態為準＋掃描池差集交叉覆核；下架宣告必經連續兩班確認（假下架紀律）。
- **「同一物件有無其他連結」覆核程序**（下架件被追問時的標準動作）：① grep 掃描池全部同址列（同巷/路段），以**實體特徵鍵**（同權狀坪＋同樓層＋同價格＋詳情 pin 座標一致，屋齡±2 年容忍）找同物件的其他 591 id——仲介標題各異，勿以標題/建名比對；**pin 座標完全相同＝最強同件訊號；同業務＋同標題＋同 posttime＝同業務自開的重複 ID**（同件多掛，下架的往往只是重複號、主掛牌仍在售，勿據下架件宣告物件售出或重掛；掛牌時長一律以 posttime 換算日期回答「掛了多久」）。找到後逐 id 跑存活覆核，「原連結下架但活件仍在」＝物件未售出、僅該仲介撤件，回報時給活件 URL＋經辦資訊。② 跨平台用 web_search「<路段巷弄>＋<精確權狀坪>或<價格>」（另可加「"<標題關鍵字>"」精確查詢撈出聚合站同件條目）——**信義官方掛牌頁常直接以 SERP 出現且摘要內含建坪/建坪單價/屋齡/樓層，snippet 即足以完成同件物理鍵判定**；品牌店頁與品牌聚合站（樂屋/中信，含 price.cthouse 503）常擋 curl，SERP 摘要本身即線索，給用戶店頁 URL 請其用瀏覽器開啟驗證，勿因 403 放棄跨平台查證。③ 信義同件存活驗證＝詳情頁 `/buy/house/<代號>` 可 curl（在售＝大頁＋含現價字串＋無「已售出」章）；⚠信義掛牌地址只到路段級（無巷弄門牌）——**本機信義池用巷名 grep 必漏件，要改以社區名或信義代號 grep**；詳情頁下方實價登錄比較表出現的門牌是附近對照案、不是本物件門牌（同 `__NEXT_DATA__` 抓錯 tradeData 座標的舊坑，比對表位址/座標一律先疑是別案）。④ 同實體多委託＋開價差要點名（議價論據）。依「同實體換代碼保留編號」紀律：報告編號保留、連結換活件並註記。
- **批量下架件兩線覆核（清單報告要求「下架→另掛或成交請註明」時）**，逐死件產兩類證據寫回 sidecar（增量 json.dump 每件 flush，可中斷續跑）：
  - A線 另掛＝web_search `site:sale.591.com.tw <路段[段]><巷>`（591 全站 keyword 檢索已鎖：列表路由 404、BFF list keyword 靜默忽略、m.591 搜尋空、地圖 bbox 只回租盤——SERP 是唯一道路）。從 URL 抽 houseid 兩種形態 `\/2\/(\d+)\.html` 與 `detail2?-(\d+)\.html`；剔除自己的在售池；命中逐個過存活驗證（見上條 status-code 判據，None 則 sleep 重試一次）；再以**搜尋 snippet/title** 做地址核對（桌面 SSR `"address":""` 恆空、BFF detail 常限流，勿靠抓頁面取地址）：同路段＋(同巷弄 token 或目標地址本無巷弄)＝confirmed，同路段不同巷＝只能附註「不足以判定同一標的」，禁寫成另掛結論。巷弄抽取 regex＝`(\d+(?:巷|弄)(?:\d+弄)?)`——寫成 `(\d+巷)\d+` 會把門牌號吞進關鍵字（「53巷1」）致整池零命中；目標地址先去过內城市前綴＋全形轉半形再切 keyword。
  - B線 成交＝MOI 實登季 CSV 建兩級索引：①區＋路段（含段）＋巷 ②僅區＋路段；面積 ±25%，註記分「同巷弄級」vs「同路段級（較寬鬆）」兩種措辭；無巷目標只可得路段級線索。報告措辭分三態：confirmed 另掛（附新 id＋活頁 URL）＞成交線索（附年月/門牌/總價）＞兩線皆無（註明可能已成交未登錄/改掛他平台/停售）。
- **用戶引用的編號在自己所有交付中都不存在**（幽靈號碼）：正典＝grep 全部任務資料目錄＋相近前綴號碼列舉＋591 開頁驗證，三者皆無則如實回報查無並請用戶確認來源報告，嚴禁猜一個「最像的」件來回答。**591 存在性正典檢查**＝`bff-house.591.com.tw/v1/web/sale/detail?id=` 直查：ware/title 全空＝該 id 不存在；591 houseid 恆為 8 碼，用戶貼的號碼位數不符＝必為誤打（多為目標 id 增插一位數），把最接近的既有 8 碼候選與另一近似 id（查 BFF 取標題）一併列出让用戶確認，確認後才執行，不得默選。
- **池建置正典=多輪掃描聯集**：舊池∪新池按 houseid 去重作候選集，詳情端緩存驗證存活，死頁才剔。重掃價值在撿新 ID，不是取代舊池。聯集去重是 first-seen-wins 時，**最新快照檔必須排最前**，否則同 id 沿用舊價、單價/比率全部過期。
- **重掃後增量對照準則**：既有 3+3 對照池可直接沿用——known＝cases.json/rents.json 現有鍵集合，只对不在其中的新 id 補跑對照（舊 id 為永久識別號、資料仍有效）。重建完成後跑殘留檢核：下架 id 集 ∩ 新主清單∪查證章必須為空，非空即管線有層沒吃新池。報告需含基線說明段（重掃日、新舊池落差、下架剔除件數、ID 不 reuse 紀律）。基線段的「下架 N 件」敘事必須是經詳情頁覆核後的數字，未覆核的 diff 數不得寫進報告。
- **重掃重建版報告的強制驗收**：①凡由資料衍生的旗標（small/低樓層/形態分類）必依新詳情值重算，不得沿用舊旗標——仲介重掛後常更正面積/形態，舊旗標會把合格新件錯留在附錄剔除區；②後處理腳本（特別放行回歸、死件剔除等）必帶存在性守門使重跑冪等，鏈中途崩潰重啟才安全；③編號制改版後，舊編號殘留在自由文字欄（去重原因「保留 <舊號>」、備註）——清洗在渲染層 esc() 統一做（regex 去前綴），驗收以 PDF 抽取文字找舊編號模式為準，只查源 JSON 會假乾淨；④覆核確認的死件必在寫入前強制剔出主清單/查證/電梯各章——詳情抓取不重抓已抓过的 id、不再驗存活，聯集池殘留會讓死件默默回流報告。
- **用實價登錄驗證「下架是否已售出」時，全零命中＝先疑欄名/鍵構造不是先下結論**：官方季 CSV 正典欄名＝`土地位置建物門牌`／`交易年月日`／`總價元`／`建物面積[平方公尺]`，資料含全形數字、第一列是英文說明須跳過——猜欄名（如 `地址`/`總價[萬]`）會得到「26 件全部查無成交」的整池假零。三大靜默全零來源：①門牌欄**已是完整路段路徑**，再把行政區前綴串上去＝必不中；②比對兩側都要 `str.translate` 全形數字＋剝「臺北市/台北市」後才可比；③交易年月日為民國 7 碼（首碼 1＝11x 年）。總價元→萬＝ **÷1e4**（÷1e8 會把成交總價全部歸 0 而欄位看似正常）。此類比對只當旁證，下架與否的終判仍只認詳情頁存活。
- **全量重掃＋雙向 diff 交付鏈（「確認沒有遺漏／標示新物件」類需求正典）**：基線池 id 清單先固定存檔 → 全量重掃新快照（零預篩）→ 雙向 diff：added（快照−基線）＝報告標【新增】；gone（基線−快照）∩ 前版各章清單（主清單/查證/電梯/法拍）才算「前版件已下架」，入下架附錄＋編號作廢，diff 全集不直接當下架宣稱（仍受詳情頁覆核紀律約束）。merge 重組會沖掉人工注入旗標（特別放行 special 等）——重組前先從 main.json 抽 sidecar 存檔，merge 後用後處理腳本逐件恢復（仍在售則保留並註記、已下架則入附錄作廢，絕不靜默消失）。新件標題含 `#` 等特殊標記者預設轉查證章。
- **重掃價格帶必須覆核到預算上限**：複製舊掃描腳本時 BANDS 是舊口徑——總價上限有放寬（或另有更高上限的姊妹任務）就必補最高價格帶，交付前以 Σ各帶 total vs jsonl 實收逐帶對帳；頂帶缺掃是無聲漏件，報告裡不會出現任何錯誤。
- **BFF list `total` ≠ 實收**：回應中混有 `type:8`＝預售/新成屋廣告牌（is_newhouse=1、建商名、價格「X萬起」或 0、面積區間、`show_price_unit`），非中古屋個體，必排除且屬正當過濾——對帳落差時先按 type 分解，勿誤判為漏頁當 bug 修（實測每頁 6-9%）。每頁實回 ~33 筆，offset 以 `len(list)` 遞增。
- **任務5A「重新掃描」類口令的具體鏈（跑前快照封存＋基線聯集重算、跑法、逐帶對帳、gonecheck 數字解讀、PDF 檔名雙日期勿誤讀）＝`references/task5a-rescan.md`**，勿再到 session 記錄裡找腳本。
- **混合 Python 環境的管線**：PDF/驗收階段開跑前先探 `python3 -c "import reportlab,pypdf"`；缺件時先試 Hermes uv toolchain 直譯器 `~/.hermes/tools/python-*/bin/python3`（已內建 reportlab+pypdf，版本變了就 `find ~/.hermes/tools -maxdepth 6 -name reportlab -type d` 定位），或對當前 active venv `pip install reportlab pypdf`；勿假設系統 python3 有 PDF 套件；requests 類抓取與 PDF 渲染需求不同時才按階段分直譯器，用錯即 ModuleNotFoundError 中斷整條鏈。

## 掛牌頁面快照存檔（下架前資訊回查）
- 需求形態＝「每件標的都有 snapshot 或表格，下架後仍能找回原網頁資訊」→ 三件套：①`index.csv`（utf-8-sig，Excel 可開）最新一期全欄位總覽 ②append-only JSONL 歷史明細（每期每鍵一列，含欄位明細）③整頁 headless Chrome PDF 快照。存檔器接在報告腳本尾端，輸入＝報告腳本另出的「本期列出之全部標的全欄位」單檔（勿逐來源檔各自拼，來源欄 enum 必與報告端逐字一致）。
- 渲染經濟：PDF 僅在 價格|坪數 sig 變動時渲染新檔（pdf_state.json 記 sig+date），未變期快取沿用；下架件保留最後一版 PDF 不刪。
- **CJK 字型是 headless PDF 的前提，不是優化**：機器無中文字型時 print-to-pdf 靜默把中文印成空白（pypdf 抽取＝`\x00` 洞，視覺檔中文全缺）。免 sudo 解法＝Noto Sans TC SubsetOTF（Regular+Bold）自 `https://cdn.jsdelivr.net/gh/googlefonts/noto-cjk@main/Sans/SubsetOTF/TC/` 下載到 `~/.local/share/fonts/`＋`fc-cache -f`；驗收＝`fc-list :lang=zh` 有字＋抽取文字含正常 CJK 且 `count(chr(0))==0`。下載後先 `file` 驗是 OTF——錯誤路徑（如 GitHub raw）會回 404 HTML 但 `-o` 仍存成 .otf 檔名、靜默中毒。字型補齊後既有快照全部作廢，需全量重渲染覆蓋。
- 1127A 實裝正典＝`~/Task1127A/scripts/{archive_1127a.py,render1127a_pdf.py,backfill_1127a_det.py}`＋該目錄 README（sig 快取、index 重建、回填寫回當期列與 index.csv）。

## 背景管線程序卫生（多階段增量管線通用）
- **進度真相＝ append 產出檔筆數（`wc -l` jsonl），不是 heartbeat∕log 尾行**：tee 到 log 的成功行會被顯示精簡∕輪轉吃掉，只看背景輸出 tail 會把在跑的任務誤判成卡死（或反之以為停滯實則在跑）；回報速率與餘量一律以產出檔計數為準。
- **重寫篩選腳本禁憑記憶手抄地理∕距離運算式**：haversine 之類公式手抄錯一個運算元會產出「0 件命中」且全程正常跑完不報錯。正解＝`exec()` 原腳本函式或逐字複製；非重写不可時，先用已知半徑內案例做回歸（命中數必 >0）再餵篩選。
- **多階段管線的零計數不是成功訊號**：某階段回報「新增 0、失敗 0」但照 Logic 應有動作時，第一嫌疑＝兩腳本間的鍵/enum 不一致（如上游值 `591售`、下游比對 `'591'`——條件永假、0 請求 0 失敗、coverage 看似正常）；先逐字核對 JSON 實際值與比對字串，再懷疑限流/封鎖等外因（誤診成限流會白跑整輪退避重試）。
- **手動重跑定期管線前先看下一次 cron**：下一次排程臨近時靠 `data/lock/pid`（活 pid）讓 kick 腳本自動跳過、防雙發；若手動版會在排程前結束，另起 guard 於排程前補鎖（起 `sleep N &` 再把其 pid 寫進 lock），事後用 `ps -o etimes` 驗證持有者續命超過排程時刻再收工。
- **長程（數十分至數小時）定期掃描的 cron 接線**：cron `no_agent` 只掛一支 kick 腳本（lockdir/pid 防重疊，上輪未結束直接 exit 0）→ kick 以 `setsid nohup` 啟動 detached pipeline 後立即返回 → pipeline 自行跑完 fetcher 鏈＋報告，完成後用 `hermes send -t <platform:chat_id>` 送摘要＋`MEDIA:` 附檔，並 runlog start/end＋清 lock。cron 秒回、agent 零 token、交付不等 agent 回合。
- **scratch（cache/scratch）會被 idle-prune（預設 24h，本機已補丁成 72h）——全量掃描的 jsonl 若只存 scratch，幾天後被靜默清掉，報告無法再補產、只能重掃全市。掃描產物生成當下即同步一份到任務目錄（`~/Task*/data/` 或 `~/.hermes/data/`），scratch 只當快取。**
- Python 在啟動時載入原始碼：背景程序跑的是啟動時的代碼版本，即使腳本已被改寫。完成時它寫入自己的舊格式結果到同一路徑，靜默蓋掉新管線產出。**改寫一個可能仍在執行的管線腳本前，先 `pkill -f <stage>.py` 並用 `pgrep -af <stage>` 確認無殘留。**
- 每條遲到的背景完成通知都是潛在污染警報：收到通知後，驗證受影響輸出檔的 mtime 和鍵數是否符合預期，再決定是否需重跑 downstream。
- **背景鏈 stdout 勿接 grep 過濾**（`grep -Ev '^+'` 這類正则寫錯會靜默吞掉全部輸出，完成後只剩 RC=0 無任何可对帳的數字）：要末不過濾、要末 `tee log 檔`；鏈成敗與各階段數字一律以輸出檔 mtime/鍵數為準，不以終端輸出為準。
- **改寫腳本前若背景程序已啟動，其啟動時刻的輸入可能是部分資料**：若資料餵入程序（如全量掃描）在選股程序之後才完成，必須以完整資料重跑選股，diff 標的 id 序列與已發布版；相同則 downstream 報告有效，不同才需重跑 downstream。
- **execute_code 內以 terminal() 跑長指令會被自動 detach 成背景**：未被追蹤的 detach 鏈與你隨後另起的背景管線用同一批中間檔互蓋，下游讀到不可知狀態。長管線一律直接 terminal(background=true)，啟動前先 `pgrep -af <stage>` 抓重複；發現雙鏈時保舊鏈、殺新鏈，再以 mtime 驗證下游已吃的檔案為最終版。
- **terminal/會話重啟會殺掉前景式背景掃描程序**：發現 log 停更且 pgrep 查無進程即重啟掃描（從 log 判斷斷點）；重要長程一律用 notify=true 註冊。
- `cp <out>.json <out>.prev.json` 作為備份是在選股/報告重跑前的必要步驟：舊版程序中途完成時可能寫入不完整結構（如只含一市的 dict），備份使還原為一條指令；重跑後以分級/分布計數 Counter 比對新舊版，分布崩壞（如某級暴增吃光其他級）即回滾 prev、只重跑報告端。
- **`pkill -f <pattern>` 會匹配到自己的指令字串**（含 write/inline 的同一行）把自己 SIGTERM、exit -15 且 pkill 永不回響：停背景鏈的正道＝`process_manage action=kill session_id=<proc_…>`（零自匹配風險，且程序若早已自行結束會明說 not running）；shell pkill 僅用於未追蹤程序且模式拆到不自匹配，如 `p=$(printf 'x_%setch' f); pkill -f "$p"; pgrep -fc "$p"`。
- **把既有腳本接進 chain 前先讀它的 argv 契約**：分片參數常是 positional 必填（`script.py <shard> <nshard>`），chain 裡只傳一個參數會靜默降成單分片跑全量（慢 N 倍、log 卻正常），啟動後先對 log 驗證各分片都有心跳。
- python heredoc 後面串接其他指令會被 terminal 自動核准守門整條打回（heredoc 本身可自動核准，拼接即需人工核准、非互動環境直接 blocked）：驗證器或任何邏輯一律寫成 scratch 下的 .py 檔以單一指令執行，其餘指令（runlog 等）另開一條呼叫。
- **execute_code 裡 hermes_tools.read_file 回傳的每一行帶 `NNN|` 行號前綴**：把它的 content 直接 write_file 回寫＝整個腳本被行號污染報 SyntaxError。日常改腳本優先用 patch 工具；非得整檔重建時先逐行 `re.sub(r'^\d+\|','',line)` 剝前綴，寫入後立即 py_compile 驗證。

## 租賃參考欄 (Ed spec, 2026-10-29, v3)
**供給現行制改版（Ed 11-16，5A 類清單報告）**：每件的租金欄改以「**目前招租中**的分租套房」為準，非實登租賃成交——supply 池當日重抓存 json（rents_live 之類），每件取 pin 直線 3km 內最近 3 筆＋800m 內分租套房月租中位，不足依序以獨立套房／雅房補列並標註類別，報告封面註明數據取得日；實登租賃成交降為輔助。
(舊 v3 規範保留如下)
Two parts per 房屋 row:
1. **租賃實價成交** (plvr 租賃資料集, rent_index.py → lvr_rent_ks.pkl, 64,556 KS rows; kind=租賃類型 整棟(戶)出租/分層出租/獨立套房/分租套房/分租雅房): 整層 refs = same district + road-substring + 面積±40% + 建物型態同類 (透天↔透天厝; 大樓↔住宅大樓/華廈/商業大樓), latest 3. 分租 refs = same district+road, kind in 套房/雅房, latest 2 — MUST label 大樓套房/公寓套房/透天套房/雅房 + 分租坪數 (Ed: 分租單價不可與整層混比).
2. **5km招租量** (供給端): rent_scrape.py scrapes rent.591.com.tw district list pages (2,831 KS active listings → rent_pool.json) → geocode every unique 路段 (rent_geo_b.py Photon+bbox, ~20min for 1318 roads) → haversine ≤5km count split 整層/套房/雅房 (lay/txt keywords). Plus **區租賃成交近12月** (需求端) from rent pkl. Report both; 「5km內無在售租盤」 is a valid finding (大樹/阿蓮) = rental market absent; 供給高+成交低 (梓官 126/44) = oversupply warning. Land rows get supply+heat only (no rent refs).
Caveats to state: 租賃實價坪數=登記面積, 月租總額比每坪可靠; 招租量=在售供給、成交=需求; distance straight-line. Full 591-rent + MOI rent endpoints recipe — also the recipe for ad-hoc 租屋 requests (card-pool 車位 determination, `距{站名}{N}公尺` landmark-proximity selection, tiered A/B/C delivery): `references/591-rent-scan.md`。
**租賃門牌級定位池正典（距離圈類需求，如「附近2km同型5筆參考租金」）**＝`~/.hermes/cache/geo_pool/ks_rent.pkl`，由官方 plvr DownloadSeason 季檔（免登入、僅近3年、字母每feed不同）經 `~/Task3/scripts/tsmc5/rent_ks_lvr2.py` 重建——舊 `/mnt/d/h-data/lvr-cache` 字母csv 與 `lvr_rent_ks.pkl`（路段級欄位）不可用於距離圈；細節與靜默零池坑見 `references/moi-real-price-open-data.md`『租賃全量』段。

## 車位第三來源：停车市场 ohmi＋PTT home-sale（Ed 12-02 選「1+3」）
- **ohmi.com.tw**（Shopify，車位約580/全站992品，出租多）bot 牆正解：products.json、product.js、/search 頁結果、predictive suggest 全封（429／417 `Unsupported buyer locale`）；**只放 sitemap／collection 頁／瀏覽器詳情**。鏈＝curl `sitemap_products_1.xml?from=1&to=99999999`（全站 ID＋image:title）→標題含「車位」初篩→Playwright 開 collection 頁過牆後**在 page 內 fetch('/products/<id>') 同源抓詳情 HTML**（sleep 350ms/筆）→欄位在 **og:description 站方結構化表單**（`出租人…停车场位置 台北市X區NN街…車位種類 平面式…`）：地址=停車場位置、形態=車位種類、租=出租人/租金詞 vs 售=所有權人/出售詞。**theme 層 `"price":` 直接是「元」**（非分；>3000萬才視為分補正）；月租 1000~30000、售價 ≥30萬。地址常僅街級（Nominatim ±150m，1km 報告層留意邊界件）。腳本 `~/Task1127A/scripts/fetch_park_ohmi.py` → park_ohmi.json（售）/park_ohmi_rent.json（租）池3km。
- **PTT**：**無 home-rent 板**（404），租車位文在 **home-sale 板**（[租/台北/…]、[問]）；`index.html` 對非 PCU IP 只回 1 篇（快取異常），**自 index1.html 起掃 20 頁**；標題含「車位」→內文解析地址/月租/形態→門牌庫定位→park_ptt_rent.json 池3km。車位文稀疏（近 400 篇可能 0 筆＝正常，勿當 bug 亂放寬篩選）；**各區板（中山/大同…）交易公告文的推文**有地址＋$月租車位出租（`site:ptt.cc <區> 車位 出租` 可挖）＝推文 Mining 擴點。`fetch_park_ptt_rent.py`。
- 新來源接入四點＝pipeline fetch 清單、report（新 src＋park_block 節＋parkR_all 併入）、watch（新 key 前綴＋純機械排除同規則）、archive 免改（PTT url 自動進正文檔）。新池檔 report 用 `ld()` 缺檔回 [] 天然容錯，可先接鏈再等抓池。

## 1127A 報告分類口徑（Ed 12-03）
- 下架重掛（Ed 12-03 定稿）：正文每件只列 1 行「→ 現刊登」正常格式（取掛牌代碼最大者＝現主刊登，從池 join 补坪/單價/樓層，行末標「（下架過）」）；全部刊登頁面列檔尾「附錄三 下架標的完整刊登清單」；全量另存 ARCH `watch_status-<date>.json` 每日快照。
- 已下架件（未見重掛＋追蹤中）每行末必附快照完整路徑：glob ARCH `pdf/<safe>__*.pdf` 取最新日期檔（safe=re.sub('[^0-9A-Za-z_-]','_',key)），無檔標尚無。

## 站方「靜默裝死」模式（12-28 實證，591 與信義都是）
- 被標記後**不回 403/429，直接掛住連線到逾時**；換指紋／換 cookie 救不了，是 IP＋頻率冷卻
- 觸發門檻低：一日內多輪測試連發（含 0.35s 頁間）就會進觀察期；**手動探測本身就是消耗**，同 IP 手動探測控制在個位數
- 恢復偵測：背景 probe loop（每 20 分鐘經 egressd 單發 1 請求）回 200 才准重跑整輪；嚴禁盲目重試轟站
- 591 API 不需 cookie 暖機（#27 誤診已撤）：先前 p2 裝死＝頁間 0.35s 連發，隔 ≥2s 正常
- 真瀏覽器軌：未註冊域名的 ERR_BLOCKED_BY_CLIENT＝閘門 fail-closed 正常；被擋時分清「閘門沒放（無 audit 行）」還是「放了但上游掛（有 page_open＋heartbeat 後 closed）」
- **egressd rate_exhausted 正解＝依異常物件的 `retry_after_s` 精確等待**（＋小抖動、設上限）：閘門回報的秒數才是真相（token 等待通常 8–30s、休息窗 200–330s），盲 sleep 固定值（如 90s）會常落錯窗、30 分鐘只過 2 件（1231A 售詳情輪實測；修後回到 ~1 件/分）。桶死活先看 `c.state()` 的 breaker/daily/tokens，健康就只是節奏問題，勿誤診成封鎖。
- curl_cffi 例外自帶 int .code（libcurl 碼）——錯誤包裝必摺 str（core #29 已修）
- **來源池詳情快取只补不刷新＝價格凍結**（事故：信義 5152MB 池 2480、實際 2450）。每期覆核正解＝`refresh_sinyi_price.py`：全 code curl 詳情，現價 token＝`"price":24500000`（元）或「總價2450萬」；404/已售出→移出池（watch 自然接住）；429/短頁(<50KB)→retry 保留現值絕不當下架；每 50 件增量落盤防 timeout。其他來源同理：凡池欄位來自可復用快取者，都要配覆核腳本進 pipeline。
- 銷售公寓「套房≥3 間 或 衛浴≥3」→ 從銷售章抽出另列獨立節。判別欄位：591＝BFF sale/detail `ware.room`（房/套房數）＋`ware.toilet`（衛浴數）＋標題/描述「X套房」regex；信義＝池「格局」欄 regex `(\d+)衛`。增量緩存 `fill_sale_shape.py`→`sale_shape.jsonl`（≤1.2km、2.6s/件、連續 3 次 429 休息 240s、增量跳已完成 id；實測 204 件成功 186、失敗者下期自動補）。
- **章節拆分類需求只在顯示層 split，原資料陣列、ITEMS、watch key 一律不動**（動了＝watch 全池誤報下架＋archive 類別漂移）；拆完自驗「各節件數相加＝拆分前總數」＋diff 0。
- 591 池無格局欄：回填後同步寫入 index.csv 格局欄「X房X衛」供存檔層篩選；信義池格局欄自帶（8房1廳8衛 之類）直接 regex。
