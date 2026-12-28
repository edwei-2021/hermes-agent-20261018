---
name: tw-auction-property-scan
description: "Use when scanning Taiwan court-auction (法拍) properties."
version: 1.0.0
author: H
license: MIT
metadata:
  hermes:
    tags: [taiwan, real-estate, auction, toestate-mcp]
    related_skills: [tw-used-moto-scan]
---

# Taiwan auction-property (法拍屋) scan & analysis

非官方來源登記∕探路結果∕官方缺口定位見 `references/auction-sources.md`。

## 看門狗（watch_*.py）操作正典
- 清點「活追蹤對象清單」（遷移∕交接∕盤點類）：逐支 watch 腳本讀 docstring 定位 BASE 目錄→讀 BASE/state.json 取標的與狀態，並對各 profile cron/jobs.json 核对该 job 暫停狀態與最後執行——**state 快照時間可能早於拍定日**（job 暫停期間無人收結果），「開標日已過∕結果未收」的件單獨標出、先手動走「結果有了嗎」查證鏈再入報，勿把停擺快照當現況；已依令刪除的任務其標的不入清單。
- 正典腳本＝`~/.hermes/profiles/watchdog/scripts/`（由同 profile 的 `wd_*.sh` 驅動、cron 掛 watchdog profile）；`~/.hermes/scripts/` 下同名 watch_*.py 多為孤兒複製檔。**改追蹤標的前先 grep 各 profile 的 cron/jobs.json 確認 cron 實際調用哪份檔案**——改到孤兒複本＝白改，且跑的舊版會繼續追已除名標的。
- 除名一個標的（拍定/停追）＝三步一次做齊：①TARGETS 刪除（正典版與孤兒複本同步改齊）②共用 state.json 刪掉該 key（不刪會被下一輪寫回）③實跑一輪確認不再告警。多份腳本共用同一 state 檔時，殘存那份每輪寫回被除名標的、抓取摘要值浮動即被誤判「變更」→ 重複刷群告警。
- 解析失敗的 fallback 佔位值（如 `{note:'layout'}`）不得覆寫已解析好的訊號、也不得觸發變更告警（既有缺陷，修復前改腳本時按此規則處理，勿讓 fallback 洗掉 good signal）。
- 告警舊值新值幾乎相同＝訊號源（搜索引擎摘要）浮動，不是狀態變更；判讀告警先比對拍次/底價/開標日等結構欄位。每日兩班制下「短時間內兩則告警」常是同標的兩次檢查各捕到一次真實遞進變更（如二拍流標→三拍→開標日公告），屬正常不是重複發送。
- 告警訊息的標題字串＝建標的時登記的固定名稱，不隨頁面狀態更新（頁面已三拍、標題仍寫「一拍」屬外貌滯後）；判讀與回報以 old/new 結構欄位為準，勿被標題誤導。
- 整組停追（整個群/整批標的）＝pause 該 cron job（`hermes -p watchdog cron pause <job-id>`，勿刪——state.json 保留、resume 即從中斷點續追）；單標的停追才走上面三步除名。`hermes cron pause/list` 只看得見當前 profile 的 job，報 "Job not found" ≠ job 不存在——先 grep 各 profile 的 cron/jobs.json 定位所屬 profile 再加 `-p <profile>`。

## When to Use
Scanning or analyzing 法拍屋/法拍土地 (court or 行政執行署 auctions): upcoming bids, 二拍起 filtering, 不點交 reasons, 實價登錄 comparison, or updating Ed's auction watchlist / daily auction cron.

## Standing criteria (Ed's 任務2, active until he stops it)
- 第2拍或更後開標（rounds "2,3,4,5+,應買"——「應買公告」是 sale_round 值，特拍/特賣在 API 沒有獨立 token、都歸應買公告；status=selling 已自動排除拍定/流標/承受）、即將開標；房屋與土地都要。排除第一拍、已拍定、公告附表不含土地或土地未知的標的（Ed 2026-10-26 修訂；no_land 只套房屋）。
- 底價 ≤ 3000 萬（除非特別吸引人）；區域：台北市、新竹市、新竹縣、台南市、高雄市；其他縣市只在折價極深時提及。
- 權利範圍：必須「全部」；低價例外放寬但 ≥1/6（詳見下方「權利範圍判定」修訂規則）；比例不明（reason 含「應有部分」而 share=1.0）一律排除，標記 unknown。
- 不點交務必附原因（占用者是誰、有無租約、持分、增建、道路用地）。
- 比較實價登錄：建坪每坪與土地每坪，不只總價。2026-10-26 改版：依各行政區（例：新竹市東區/北區/香山區）各自選總價最低前10與每坪最低前10，分兩種清單。
- 輸出四檔（~/purchase/，檔名含日期）：法拍房屋清單、法拍土地清單、房屋實價登錄、土地實價登錄。實價檔每節標「對應法拍標的案號」與清單案號欄對照，檔尾附實價來源 text URL（rcl.land.gov.tw／data.gov.tw／esvc.fnp.gov.tw／toestate.tw）。
- 輸出：繁體中文純文字（無 Markdown），≤4500 字元。交付送 Telegram 群「購買物品及房地產諮詢」(telegram:-1004465846558)＋TG Home（舊群 -5328108646 因 supergroup 轉換已作廢，禁再投遞）；純文字格式要求不變。

## Primary source: ToEstate public MCP (免登入免金鑰)
Endpoint `https://toestate.tw/mcp`, JSON-RPC over Streamable HTTP. Server is stateless — call `tools/call` directly, no initialize/session handshake needed:
```
curl -sS -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' --data-binary @- https://toestate.tw/mcp <<'EOF'
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_foreclosures","arguments":{...}}}
EOF
```
- Pitfall: use curl's DEFAULT User-Agent. Custom browser-like UAs and Python urllib get Cloudflare 403.
- Pitfall: the SSE response is one giant `data:` line — write curl output to a file with `-o` and parse the file; piping through terminal truncates the line and json.loads fails.
- **每日 200 次呼叫配額**（per key；匿名端點共用同池）。額度耗盡時 HTTP 仍 200、SSE data 行回「額度」字樣訊息——照 parse 會得 items=[] 全縣市 0 件的靜默假零。任何全縣扫完必先在 raw 輸出檔 grep「額度」，全零必先疑配額再疑事實。金鑰自助取得：toestate.tw/mcp-guide 頁面 → 接入流程 → 範例連結的 `?api_key=`。**`tools/list` 不計入配額**——額度耗盡時仍可用它查 schema。
- `analyze_foreclosure` 輸入 schema 僅 `{lot_key, full_text}`——無案號/地址參數，直接傳案號必回「必須提供 lot_key」；批量深度分析前要先從 get_foreclosures 清單拿 lot_key（清單呼叫同樣計入配額，預算＝件數×2）。全台大掃描 exceed 200 次時：先用 `~/.hermes/data/auction_raw/` 快取出初步報告＋說明覆蓋缺口，深度分析排一個 0 點後的一次性 cron（配額 00:00 重置）補跑，白天勿重試硬打。
- 定額分頁：get_foreclosures `limit` 上限 200，某縣市命中 >200 時要加 `sort:"price"`＋價格帶切分（如 <100萬 單掃）才不會截斷丟件。

### get_foreclosures args
`county` (e.g. 台北市), `status:"selling"`, `kind:"house"|"land"`, `rounds:"2,3,4,5+,應買"`（不認識的 rounds token 會被靜默忽略→回傳全部拍次，勿亂加「特拍/特賣」）, `max_price` (元), `hide_suspect:false` (include >5成折價標的 — they are exactly the cheap tier Ed wants, with defect caveats), `sort:"price"`, `limit:200.
List items carry: floor_price, main_area_ping (houses only), sale_round, sale_date, delivery.label/summary (不點交原因), land_share, is_full, court, source, lot_key.

### analyze_foreclosure (lot_key) — per-lot depth
- Land lots have NO area in the list — this call supplies it: `facts.land[].area_m2` (÷3.31 = 坪).
- `market` = weighted nearby 實價登錄 comparison (元/坪, excludes carports); `district.*.median_ping` = district median; `lot.delivery.usage` = full 點交/占用 text from the notice.
- Other tools: `search_transactions` / `get_comparable_transactions` (實價登錄), `get_foreclosure_notice` (公告原文), 55 tools total — `tools/list` schema dump worth caching.

## Data-freshness rule
Court-sourced lots can lag reality by ~2 weeks (seen 地院 data frozen mid-month). Never let Ed bid off this feed alone — re-verify the exact case at `aomp109.judicial.gov.tw` before any 投標 decision.

## 權利範圍判定（critical — Ed 抓出過的錯誤）
- 規則（Ed 2026-11-03 修訂，取代舊 ≥1/3／低價 ≥1/6）：僅列權利範圍 100%（「全部」）**且基地非共有持分**的標的——建物全部但土地持分<100%（權利欄會顯示「全部・土地持分X%」）、任何持分、比例不明、公告未驗證者一律排除且不列出（含湊數列，各表不足10件不硬湊）。
- 清單層的 `land_share`／`is_full` 不是產權比例（迪化街案 land_share=0.998 實為 1/168 持分）。絕不可用 land_share 判定權利範圍。
- 正確來源：`analyze_foreclosure` → `facts.land[].rrange`／`facts.building[].rrange`，值如「全部」「168分之1」「公同共有10000分之789」。解析：N分之M→M/N；全部→1.0。多筆標的取最小比例（最弱一塊決定可用性）。
- 連 reason 沒寫「應有部分」的標的都可能是持分 → 每個標的都必須逐件 analyze 驗證，不能靠清單文字。
- 管線三腳本（皆增量式，每日依序跑）：
  1. `~/.hermes/scripts/auction_rights_scan.py` → auction_rights.jsonl（存 raw rrange 清單）
  2. `~/.hermes/scripts/auction_market_scan.py` → auction_market_g6.json（持分 1/6~1/3 標的的市價參考 reference_total，多數持分標的無可比案例→無估算）
  3. `~/.hermes/scripts/auction_report_gen.py [日期]` → auction-report-日期.md（自己從 jsonl 重算判定，規則改這裡）
- 單價規則（Ed 2026-10-26 修正，取代舊「換算全件單價*」）：房屋單價＝底價÷總坪數（每坪建坪），不做持分換算、不加 *；土地＝底價÷持分面積。持分標的在「每坪單價」表不再人工調整排序（adj_unit 同式）。
- 房屋權利範圍以公告附表「建物權利範圍」為準（Ed 抓出：公寓華廈土地持分 113/10000 但建物全部＝整戶全權，舊版誤用土地持分判 lt_sixth＋單價爆炸成 3,700萬/坪）。auction_notice_scan.py 下載公告 PDF（analyze notice.archive_url）解析附表建物段 → auction_notice.jsonl {building_rranges, has_land, has_building}。report_gen：建物 token 含「全部」或「1分之1」→ full（土地持分僅附註 land_note）；否則取建物持分 min；無建物列（未保存登記）才退回土地持分。no_land（不含土地）判定優先序：API facts.land 有土地列（rights jsonl land_rrange 非空）＞PDF 土地段 has_land＞未驗證不排除——PDF 土地段偵測在多版面會誤報 no-land（土地持分列跑進建物段），只能當 fallback。
- notice PDF 解析陷阱：(0) PDF 下載端點有長效 429 配額：連續 ~280 件（0.2s 間隔）後全線 429、MCP API 卻仍 200，且 2 小時內解不開（日配額型，非短窗限流）。教訓：sleep 1.2s＋429 只輕退避 2 次＋斷路器（連續 5 件 parse_failed 即 BLOCKED-ABORT，絕不狂打延長封鎖）＋排到隔天清晨配額重置再重跑；done set 要排除 parse_failed（429 會伪装成 parse_failed、err 欄為空）。(1) 專案 venv 無 pip/pypdf——必須用 Hermes python（~/.hermes/tools/python-3.14*/bin/python3）跑，已入 city_run 鏈。(2) 不可把全文空白全砍再抓「N分之M」——價格與分子會黏連（168分之1+271,360元→誤讀分子）；正規化為單一格後用 r"\d+\s*分之\s*\d+"（分子以空白為界）。(3) 表格頁錨點＝「財產所有人」頁起、含表格特徵的後續頁。(4) 段界用彈性空白 regex（基\s*地\s*坐\s*落、點\s*交\s*情\s*形——原文有全形空格/\xa0）。(5) 建物段（建物門牌→點交情形）會混入土地持分 token（多列標的交錯）→「全部」優先於 min。(6) 土地持分仍以 API facts.land[].rrange 為準（已驗證與公告一致），PDF 只取 has_land 旗標與建物範圍。
- 報告交付：四檔由 report_gen 同時寫 ~/.hermes/data 與 ~/purchase，回報只給文字摘要＋路徑，不用 MEDIA:（改送 TG 群後此規則仍保留——TG 虽可传檔，Ed 定的正典是檔路徑文字；舊 LINE 通道則因檔案上傳只收 pdf/doc/xls/ppt/txt，.md 附件必失敗）。
- 行政區補齊（auction_district_scan.py → auction_district.json）：新竹市等地址常省區名且清單 town 欄為空字串或全形空白（\u3000，strip 後為空）；土地用 search_lands(county, section=段名含「段」) 取 item.town（例：新竹市力行段→香山區，不可猜），建物用 search_transactions(county, address=路名) 取 item.town（回傳欄位是 town/address_norm，無 address/addr）；段名 regex 須 (?:市|縣)(?:區鄉鎮)?([名]{1,8}?段)，否則 CJK 類別會把縣市名吃進段名。report_gen 的 district() 順序：地址 regex→town 欄→DIST 快取→(區待查)。
- 交叉驗證可用 988屋 `https://auction.988house.com/detail/<id>`（Ed 用過，欄位：土地/建物逐筆持分）。
- 溯源 URL：ToEstate 每件標的詳情頁 = `https://toestate.tw/foreclosures/lot?key=` + urllib.parse.quote(lot_key, safe="")（含公告、現況、市價比較）。報告表格每列附「來源URL」欄供 Ed 溯源（Ed 2026-10-26 要求，auction_report_gen.py 已實作）。
- 使用分區/類別（土地）：analyze_foreclosure facts 無此欄。兩層來源（腳本 auction_landuse_scan.py → auction_landuse.jsonl，報告標 source）：(1) get_foreclosure_notice 公告原文 regex；常見寫法「使用分區為第二種住宅區」「土地使用分區為特定農業區農牧用地」（合併寫法拆成 分區/類別）、「使用分區：山坡地保育區 使用類別：農牧用地」；避開 boilerplate「土地使用分區於投標時是否已變更」（分隔符必須是：或為）。(2) 備援 search_lands(county去臺、section去「段」、land_no含子號)→zoning_text；必須先剝掉地址的市區再配段名（否則 CJK 字元類別會把「臺北市內湖區碧湖段」整串吃掉）；zoning_text 格式雜（「特定農業區 / 交通用地」、「都市:其他:道路用地(公共設施用地)。63/2/1」——先砍「。」尾、取最後一個「:」後段、只在兩邊都像分區時才拆「/」）；只收錄有成交紀錄的地號，命中率約一半；報告中 land_db 來源標「†」。

## 城市子任務模式（Ed 2026-10-26 改版，降低處理時間）
- 任務2 拆為「第二任務(城市)」子任務：台北市/新竹市/新竹縣/台南市/高雄市（可新增）。目前啟用清單＝全部五市（2026-10-26 起全啟用），一夜依序跑完可能跨到凌晨；每市四檔檔名含(城市)，例：法拍房屋清單(高雄市)-日期.md。
- 執行入口：`bash ~/.hermes/scripts/auction_city_run.sh 城市`（內含 list_update→rights→notice→landuse→area→txn→district→market→report_gen，全部帶城市參數）。所有掃描腳本支援城市參數（argv 帶 市/縣 結尾參數→只處理 addr 前綴符合的標的，增量寫入共用 jsonl 不受影響）；list_update 帶城市參數時只抓該市且 GONE/合併只動該市標的（其他城市 items 保留，勿拿單市 TOTAL 誤判清單縮水）。
- Ed 規則(2026-10-27，適用所有排程任務)：任務當天做過一次即不重做，除非 Ed 個別要求（個別要求由主對話手動跑）。cron prompt 已內建：任務2 每個城市先查 ~/purchase/法拍房屋清單(城市)-$(date +%F).md 是否存在，存在即跳過該市。
- 提前跑單市（Ed 說「可以提前做 任務二 XX市」）：只跑該市 `bash ~/.hermes/scripts/auction_city_run.sh 城市`，完成後照常回報重點＋四檔路徑；今晚 19:00 排程會因上述當日檔案檢查自動跳過該市。絕不可 touch 該 job 的 .scan-done-<jobid>-<date> marker——marker 是 per-job 涵蓋全部啟用城市，touch 了今晚排程會跳過其他還沒做的市（不同於單一 job 的機車掃描，那個提前跑完可以 touch）。
- 執行方式：city_run 常超過 terminal 前景上限（約 420s 即被硬殺，要求再高的 timeout 也無效）→ 一律 background=true＋notify=true 啟動，日誌 `>> ~/.hermes/cache/scratch/auction_<城市>_<日期>.log 2>&1`，完成通知到達後再 tail 日誌＋解析四檔回報。被中斷也安全：管線全增量，重跑從中斷點快速接上。
- notice_scan 出現 BLOCKED-ABORT（連續 5 件 PDF 失敗）＝前一晚全量跑完後 429 日配額尚未重置，屬預期且無害：管線繼續、report_gen 照常出四檔（該版「建物權利範圍」欄＝備援值）、待補公告下次執行自動補，補齊後必須重跑各城市 report_gen 覆蓋備援版。LINE 回報加一行「公告PDF限額、N件明日補」即可，勿除錯、勿重試狂打（會延長封鎖）。背景 job 的 notify 若被拒（"notify must be true/false"），改傳 ['PATTERN'] 列表形式。
- 摘要解析（從 report md 抽 LINE 重點）：`###` 表頭與 `|` 表格之間隔一個空行，regex 必須寫 `### (總價最低[^\n]+)\n\s*\n((?:\|[^\n]+\n)+)`，少 \s*\n 會全部匹配不到。LINE 摘要格式（Ed 接受）：每區一行「區名＋底價萬＋點/不＋地址前8字」（11-03 起 md 只含 100% 持有標的，無需再標持分%／不符合原因）；開標提醒按日期分組——開標日＝今天的只標「已開標・僅記錄」（法院開標在上午，回報時已過），明日～一週內的列成可行動清單（案號尾碼＋拍次＋點/不＋底價）。
- 實價登錄檔表格第一列＝法拍標的本身（Ed 2026-10-26）：不用新增欄位，直接在每張對照表的表頭下第一列填入法拍標的資訊——總價欄＝底價、單價欄＝與清單同式（房屋＝底價÷坪數、土地＝底價÷持分面積，不換算、無 *）、坪數/使用分區/權利範圍照填，地址欄前綴【法拍】含案號拍次，成交日/距離/樓層/屋齡/格局/車位價等不適用欄位填 N/A；查無附近成交時仍輸出表（只第一列）。土地表同規（地號欄＝【法拍】案號・拍次，持分成交欄填權利範圍）。
- 清單表格（Ed 2026-10-26）：每行政區四表——總價最低前10・點交／總價最低前10・不點交／每坪單價最低前10・點交／每坪單價最低前10・不點交。點交分組規則：delivery 含「不點交」或以「點交」開頭以外（部分點交/見公告/空白）一律歸不點交組。
- 列出規則（Ed 2026-11-03 修訂，取代舊「湊滿10個補不符合列」）：各表僅列 100% 持有且基地非共有持分的標的、上限10件，不足不湊、任何其他權利範圍／不明／未驗證者全文不列出（含實價登錄檔涵蓋範圍 USED 也只含 listed）。report_gen KEPT=("full",)＋no land_note 過濾；fail_reason／不符合原因欄僅供除錯，不再出現在表格。

管線順序：auction_list_update → rights_scan → notice_scan（Hermes python）→ landuse_scan → area_scan → txn_scan → district_scan → market_scan → report_gen。
- 附近三年實價登錄成交（Ed 2026-10-26 新增要求：距離不限、相似度不限、逐筆列屬性）：auction_txn_scan.py → auction_txn.jsonl。建物用 get_comparable_transactions(address, years=3, radius_m=50000, limit=10)（回 comparables 含 distance_m/date/total/unit/area/floor/age/building_type/rooms/parking/remark；地址必須是可定位道路地址）；地號型地址 geocode 必敗 → 退 search_transactions(county,town,date_from,limit) 標 src=town。土地用 get_land_section(section_key="縣市|區|段|小段")（回 n_3y/median_ping_3y + lands[] 逐地號 last_txn_date/last_unit_price_ping/zoning_text/last_is_share）；地址含空格必剝；段名 regex 主段必須非貪婪 {1,8}?段 否則「大壢段下大壢小段」整串被吃掉；省轄市（新竹市/基隆等）地址常省區名 → 第二段 regex 無區時 town=縣市名（與 list_land_sections 回傳格式同，如「新竹市|新竹市|延壽|」；list_land_sections(county) 可反查段→區對應）。n_3y/median_ping_3y 可能為 0/None 而 lands[] 仍有近年成交 → 顯示筆數用 max(n_3y, len(lands))，不可直接顯示 n_3y。search_transactions 的 address 參數對段名無效（只匹配道路地址），土地成交無法用它查。報告：主表加「3年內實價成交」摘要欄，每區另附逐標的明細表（每筆成交全屬性）。
- 土地面積/單價（Ed 指正 2026-10-26：報告不可再出現「僅建物有面積資料」）：清單 API 對土地無 main_area_ping → auction_area_scan.py 用 analyze_foreclosure facts.land（逐地號 area_m2/share_m2）→ auction_area.jsonl。持分面積＝area_m2×權利範圍；單價＝底價÷持分面積（實得每坪，不再除持分、不加 *）。建物面積仍用清單 main_area_ping。
- 使用分區最高優先來源＝公告財產表「備考」欄（逐地號，regex「地號 面積 權利 價格元 備考 分區、類別」，auction_landuse_scan.py 存 rec["rows"]，報告以 (鄉鎮市,地號) 建 NOTE 圖）＞公告原文 regex＞地號庫†。
- ToEstate 公告 section 切分 off-by-one：get_foreclosure_notice 某標的的 section 內財產表列可能是相鄰標的地號（例：|6|=613 的 section 表格列顯示 614），但 notes（最低價額合計/保證金）屬本標的 → 地號歸屬一律以 facts.land 為準，不可由 section 表格列推定；備考以全案所有 section 的 rows 彙整後按地號反查，規避錯位。
- 交叉驗證：988house 詳情頁（web_extract 可直接抓，含 拍次/總底價/總坪數/坪單價/使用分區/拍賣紀錄）與法院公告 notes 一致（613 案：19.2萬/48.4坪/0.4萬每坪 ✓）。第三方站可驗證但報告以法院公告為準。
- Python re 陷阱：字元類別內含 \" 與 \\ 再接可選群組 (?:...)? 在 Python 3.14 會炸 unterminated subpattern；字元類別改用 "[^\\s，。；、()（）]" 由變數拼接。

## Cheap-tier interpretation (how to read the bottom of the list)
- The cheapest rows are almost always 持分＋不點交: low price = partial ownership + court won't deliver possession. Always surface 持分比例 and a one-line reason (債務人占用／第三人占用／查無債務人占有部分).
- Absurdly low 每坪單價 usually means a legal definition defect in delivery.usage (土地為既成道路、無通行權、未辦保存登記建物) — read it before presenting the lot as a bargain.
- 土地「底價 <100萬 × 三拍起/應買」近乎同一族群：土地要跌進百萬以下幾乎必經多輪流標自然遞減到應買階段，一二拍就掛百萬以下的件極少——「只要三拍起或應買」的篩選對低價土地帶不等於縮小池，真正篩選力在權利範圍與使用分區。該價格帶的便宜土地多數＝道路殘留地、公設保留地、保護區、農業區零星小地、山坡地，逐件查使用分區＋面積才算得出投資價值（<3 坪畸零、道路用地直接排除）。

## 任務3B（法拍×台積電範圍/獲利空間，Ed 11-02 首跑：台南×高雄）
輸入＝任務2 當日四檔清單 md（勿重掃 API）。產出四檔 txt（~/HousePurchase/，純文字清單式非表格，同 3A 風格）：任務3B-台南×高雄-法拍{房屋,土地}-{台積電近距|獲利空間}-日期.txt。
- 台積電近距定義（Ed 11-03 修訂，取代四角方形框制）：以廠區中心座標為圓心、**半徑 3km 的圓**內始入選（raw haversine ≤3.0，圓周含界）；圓外或無法定位→不列。所列距離＝物件實際門牌坐標**至廠區中心**直線（圓內必 ≤3km）。實作 3b_run fab_specs＋範圍判定（hav≤3.0）、report3a_v3.fab_inbox、report_cy.fabkm 三處同口徑（正典皆用圓形過濾，不再讀 corners_km3）。corners_km3/site_box 仍存 fab_bounds 供他用，但不再作範圍與距離基準。土地段號無法精確定位（門牌庫/OSM 均無地號），禁行政區中心近似 → 土地 B 檔改用鄰園區行政區清單（台南：善化・安定・新市・歸仁／高雄：楠梓・橋頭），不標距離、檔頭說明。
- B 檔空結果必獨立佐證：某市台積電近距 0 間時，回報前自己由 rows3b 各件 ll 至各廠中心 haversine 複算一次，並把最近一件的實際距離寫進回報（例「最近一件楠梓 3.13km，全在圓外」），讓 Ed 能區分「真沒有」與「篩選漏失」。
- 距離爭議查核（Ed 質疑報告 km 與 Google Maps 量測不符）：先用存檔座標複算→再以 door.db 門牌／OSM Overpass／Google place pin 三源驗兩端點→最後 Google 自算駕車路線定讞；Google 駕車 ≈ 報告直線 ×1.0–1.3 即報告正確，錯在用戶量的端點（常見落到舊園區同名POI）。Google Maps 文字搜尋必加視野錨定 `/maps/search/<query>/@lat,lng,zoomz?hl=zh-TW`（否則依 IP 定位回其他縣市同名點）；駕車路線 `/maps/dir/<A>/<B>/data=!4m2!4m1!3e0?hl=zh-TW`。完整程序與 22廠 真址/陷阱端點清單：`references/fab-distance-verification.md`。
- 房屋定位 scripts/door_geo.py（DoorDB.geo，地址含市區全名；資料 /mnt/d/h-data/geo/door.db 280MB 持久）。庫 miss 多為鄉區舊地名；Nominatim 對台灣巷號基本全軍覆沒（別浪費時間），確認該物件不在廠區附近（道路級反查距離>10km）即可放過——A 檔不量距離。
- ⚠ door_geo.py 曾漏掉子午弧收斂係數（TM2 TWD97→WGS84 反算式），全台北市坐标系统性偏移数百公尺（11-13 修復，以 pyproj 往復驗證 0 誤差；備援級數式最大殘差 592m）。凡 11-13 前用 door_geo 反算座標產出的距離/圓過濾結果都不可信，必須重跑；修改投影公式後一律用 PROJ/pyproj 對同一組點往復驗證才准出報告。
- ⚠ 定位必經 OSM 路名驗證（Ed 11-03 抓出：door.db 在楠梓清豐一路/二路整段錯位 600m，「清豐二路306巷」查出的座標實際落在惠忠街/惠正街惠民里）：門牌庫點拿去 Nominatim reverse 回的路名與地址路名核心字（road_core 剝 路街巷道+數字+一二三…）零交集 → 來源錯位，改用 OSM 正查點；巷道正查無圖資→退回主幹道層級（路名+區+市，osm_lookup 內建退回）；反查無路名或無 OSM 反證點 → 保留原點但 geo_lv 加 '?' 前綴，報告標「距離僅供參考」。教訓：禁止用單純距離門檻判錯位（>0.5km 版曾把 64/99 正常巷道點誤換成巷道中點——長巷門牌 vs 中點 legitimately 可差 500m），只能靠路名比對。快取 b3/osm3b.json（None 值須清除才會重查）＋osmr3b.json（反查，key=點座標5位小數）。
- 折價＝底價單價÷**附近同類型近3年實價登錄中位單價**（Ed 11-03 二修：行政區中位數禁用，「實價登錄一定要附近同類型、最好 2km 內」）：房屋＝半徑2km內同建物形態成交中位（不足依序放寬 電梯同族2km→同型3km→2-3km不限型≥5，皆註記 lv）；土地＝同段同使用類別近3年≥3件；<3件不列比率、不進排行。前置：geonear.py geo tn/ks 建 geo_pool/{tn,ks}_bld.pkl（door.db 門牌定位實價池約18分，lvr 更新後必重建；池檔在 ~/.hermes/cache/geo_pool/，同日重跑可沿用）。**池/分母必健檢：建格或取分母前排除 ping<5（車位、小持分）與極端單價（<4 或 >150 萬/坪，登記誤植）**——偏區同型樣本少時幾筆極值件就能把 2km 中位拉數倍、製造假折價（3A 實測分母 97 萬/坪）。鏈序：parse→run→typ→near→extra→report——⚠ 3b_typ 讀的是 rows3b.json（run 的輸出），typ 跑在 run 之前只會判到舊 rows 的兩三筆且毫無錯誤；run.py 無 argv、直讀 targets_3b.json（scripts/3b_near.py＋geonear.py；3b_med.py 行政區中位作廢僅供診斷）。
- 土地匹配陷阱：段名正則必用 ([^市區段]{1,6}段)——用 [一-龥]{1,8} 會把「台南市七股區七股段」整段吃進去→土地全案「同段不足」（11-04 實教訓）。lvr pickle 為 tuple：建物=[0]、土地=[1]，土地已含 '_unit'/'_ping'/'鄉鎮市區'/'土地位置建物門牌'（正體鍵）。typ3b.json 若被重複鏈覆寫剩 1 筆→房屋全變未知型掉「不限型」——跑 near 前必驗 rows×TY url 命中率。typ_of 判定「電梯」先於「華廈」（華廈含電梯歸電梯大樓，同族可比）。假折價規則（11-02 定案）：筆數正則必須 re.search（土地格式「段內3年12筆」，re.match 全錯）；比率<門檻(房屋0.15/土地0.25)者不進 A 檔排名、檔尾統計＋B 檔列內警示（持分/未保存建物/農保地假折價；土地 p25≈0.37，門檻過鬆會混入垃圾）。
- 六腳本正典（依序跑：parse→run→typ→near→extra→report；typ 依賴 run 的 rows3b.json，見上條鏈序教訓；自建立 scratch/b3 目錄，全部可重啟；副本另存 ~/Task3/scripts/b3/）：scripts/3b_parse.py（md→targets：## 區名追蹤、URL 去重、15 欄分割）、scripts/3b_typ.py（建物形態判定→typ3b.json；SERP 未知的寫 serp3b.json {url:{guess:[型]}} 再重跑）、scripts/3b_med.py（行政區實價中位分母→med3b.json，無參數）、scripts/3b_run.py（geo cache＋範圍/比率→rows3b.json；fab_bounds 正典路徑＝~/共同任務A/（CommonTasks 內是 README 誤指）；⚠ report 讀 t['door'] 但 run 只寫 addr——缺 door 欄時先以 addr 補寫 rows3b.json）、scripts/3b_extra.py（〔附近實價登錄買賣〕＋〔附近出租案件〕配對→extra3b.json）、scripts/3b_report.py（四檔渲染）。帶日期 argv。房屋 15 筆/市、土地 10 筆/市（Ed 11-03 確認③）。⚠ 3b_parse 必須跳過任務2 md 的非標的列（不符合原因欄 why 非空，或權利範圍含「持分」——含「全部・土地持分X%」建物全部但基地共有持分者，Ed 11-03 一併排除）——漏-filter 會讓持分案件混進 3B（曾抓出 25 件混入）。⚠ execute_code 內 terminal() 長指令會被自動 detach 成背景（重覆起兩條鏈會互打）——長步一律直接開 terminal background=true 並先 pgrep 查重複。
- 建物形態必判（Ed 11-02 要求：透天標的的實價/出租比較必須同形態才有意義）：3b_typ 四層判定＝實登同門牌建物型態欄→現況文字（X樓(頂樓)/X至Y樓/電梯/整棟/未保存登記≈透天）→地址樓層（≥7F大樓/4-6F華廈/≤3F公寓推定）→同路段同坪數實價形態多數決（≥3票）→仍未知則 SERP 查「透明房訊 {門牌}」（標題含「N層樓 透天」）寫 serp3b.json 再跑。SERP 兩輪制：第一輪常只回透明房訊/104 網站通用頁（blob 無形態詞＝未命中，勿直接放棄）；第二輪改查「{市}{區}{門牌含巷號} 法拍屋 建物」命中率近乎全收（實測 21/21 未知件全補齊）。形態詞優先序：透天→電梯/大樓/大廈→華廈→N樓公寓歸透天→公寓。實登陷阱：建物型態「三樓公寓」＝3層透天非公寓，純「公寓」才是舊公寓，cls_of 已處理。樂屋/591 頁面有 Cloudflare 牆 curl 直接抓必擋，標題線索走 web_search SERP（透明房訊收錄全）。report 每房屋件標「建物形態：X（判定來源）」，形態不合的實價附「※形態不合」、出租標「房型不同/非透天描述」；未知件明講「比對未限定型態」。
- 3b_extra 資料源＝~/.hermes/cache/lvr/ 四 pkl（lvr_{tn,ks}.pkl 買賣、lvr_rent_{tn,ks}.pkl 租賃）＋租盤池 ~/.hermes/data/rentpool/rent_pool_tn_ks-<取池日>.json（591 在租盤，台積電3A 取的全市池，键=市/區/cid，1–2 週内可用；過舊須重跑 3A rent_pool3a.py 重取）。無建物型態欄→同區+路段+坪數窗配對；土地用同段+分區相容+面積窗，日期序 top3；出租只配房屋（土地檔標「無住宅出租比較」），持分案件出租報酬率附警示。實價頂3 附案號＋Google 門牌直連（Ed 11-02 要求「不要讓我去查詢」：lvr 官方站案號無深連結——POST+token、list.jsp GET 參數不吃、舊 jsp 站 115-04 停編；萬居價 price.houseprice.tw/list/{市}_city/{路段}_kw/ 路段頁真人可開但 bot 403 無法程式化，故正典=「門牌全稱」實價登錄 的 Google search 直連，第一筆即萬居價/信義該筆實價列；glink() 已內建全形數字轉半形），出租頂3 附 rent.591 原始連結（Ed 11-02 補入要求）。lvr 正典原始層＝`/mnt/d/h-data/lvr-cache/season/*.zip`（買賣+租賃同 zip、縣市字母為檔名前綴、ext/ 空目錄屬正常）——結構、新 feed 命名陷阱與可重建性三步查核：`references/lvr-raw-data-cache.md`。

## 二級分析（地標周邊×獲利空間，10-31 舊版）
Ed 要求「接近某地標（台積電廠區等）＋有獲利空間」的整理時：直接解析當日清單 md（勿重掃 API），行政區中心 geocode＋直線距離半徑（半徑由 Ed 給定，如 15km），折價＝單價÷清單「3年內實價成交」中位單價。表格每列必須標示最近廠區「名稱」＋距離（如 2.1km·楠梓(22廠)），不能只给 km（Ed 10-31 明示）；台積電錨點：台南南科園區 23.1059,120.2801（6/14/18廠）、台南善化廠帶 23.1323,120.2969、高雄22廠 22.7105,120.3110（實際廠址＝後壁・宏南里園區北路1號、原高煉廠區；舊值 22.7283,120.3262 只是舊園區質心、非22廠所在，舊園區工業路側同名POI是驗證陷阱——見 references/fab-distance-verification.md）。行政區 geocode 一律用「城市+區」全名、cache key 用 (city, district)——裸區名會解析到錯市或中國同名地名（安定區→甘肅、鹽埕區两市同名）污染共用 geo.json；距離 >100km 即壞 geocode，剔除。完整流程與解讀規則：`references/proximity-profit-analysis.md`。

## Secondary / fallback sources
- 雄信不動產 `https://www.xn--vuq951avsesl5d.tw/auction_list.asp` — structured table (拍次/點交/底價/每坪單價), anonymous, south-heavy; good cross-check.
- 法拍通 app.fapatong.tw — 多數頁有登入牆，但 `/results`（開標結果·拍定成交全日表：成交日/縣市/地址/法院拍次/底價/成交價/溢價/約當行情折數）免登入即可用 browser 渲染讀取，是「某件今天開標結果出來了嗎」的最快來源（每日下午更新，前幾日結果都在）。件不在該表＝可能流標（此表只列拍定成交）。
- 「結果有了嗎」查證鏈（正典）：fapatong `/results` 命中→拍定價與溢價直接可報；再用 ToEstate get_foreclosures(status=selling) 該件消失＋天门/104 詳情頁下架 三重佐證（ToEstate 文件定義：下架＝拍定/撤銷）。rtjt 司法院原站可能 DNS 解析不到，不必糾結，fapatong+ToEstate 組合已具司法級效力。
- ToEstate web UI ignores URL filter params server-side — always use the MCP, not the website.

## Persistence & schedule
- Watchlist: `~/.hermes/data/auction-watch.json` (items keyed by lot_key); raw API responses: `~/.hermes/data/auction_raw/`.
- Cron `auction-daily-scan`（每日 19:00，自 11-18 起住在 **scanner profile**——一切操作用 `hermes -p scanner cron ...`；deliver=telegram:-1004465846558,telegram:6492216968；投遞憑證取自 scanner profile 自己的 .env，流程見 hermes-agent 技能的多 Bot 拆分指南（multi-bot-profile-split）；與機車掃描 18:00 相隔一小時，另有開機 catch-up timer）：diff new lots, 7-day bid-date upcoming, floor-price drops; analyze top cheap lots for market price; report changes or explicitly 「今日無新增」。管線步驟與啟用城市清單以 cron prompt 為準（含 txn_scan）——本檔的啟用清單可能滯後，改城市清單時兩處都要改。

## 單一標的長期狀態追蹤（1108A 模式，11-08）
- 用法：客戶要求「追蹤某法拍標的直到狀態改變」→ Hermes cron `no_agent=true + script=watch_<案號>.py`，schedule 一日兩班（如 `30 12,19 * * *`，開標 09:30 後當日可捕更新），deliver 到客戶頻道、failure_deliver 到管理 Home。
- 腳本合約（watchdog 慣例）：stdout 空＝不投递不打擾；stdout 有文字＝變更告警原文投递；快照存 state.json，首次執行静默存基線；歷史 append history.jsonl。現成腳本正典：`~/.hermes/profiles/watchdog/scripts/watch_*.py`（watchdog 系列 job 與腳本已遷 watchdog profile——`hermes -p watchdog cron ...`；cron script 路徑必須是 profile 自身 scripts 目錄內的實體檔，symlink 外逃會被拒；`~/.hermes/scripts/watch_165110.py` 等同名舊檔保留但視為凍結，改腳本只改 profiles 版或兩邊同步）。
- 三來源交叉解析（實測可 curl 直取、無 CF 牆）：uhomes `foreclosure/detail/<id>`（開標結果/公告底價/開標日/拍次）、104透明房訊 `/Sales/<lid>/<id>`（拍賣日+拍次+底價、目前拍次行）、樹懶 `treelazy.com/real-estate/<市>/<區>`（地址行匹配→底價/第N拍/待拍拍定流標）。ToEstate get_foreclosures 只含在售件、已結案查不到，不可當追蹤源。
- 正規化陷阱：拍次一律轉 str（'3' vs int 3 不符會天天误報變更）；狀態同義詞歸一（待拍/待標中→待標、得標/賣出→已拍定）；merge 優先序 uhomes>104>樹懶。全源失敗計數，連續 6 次才報一次（防瞬斷騷擾）。
- 關鍵變更（拍定/撤回/新拍次底價）通知附 aomp109 官方複核提醒；拍定後主動詢問是否停止追蹤。
- 官方複核入口正典：法拍＝`https://aomp109.judicial.gov.tw/tw/cp-1059-1381-1.html`（以案號或門牌搜尋，各拍次底價／結果公告以此為準）、金拍＝tpkonsale.moj.gov.tw。「追蹤狀況如何＋提供網址」類回報＝逐件列 目前拍次／底價／下次開標日／狀態（待標・流標・拍定）＋各來源詳情 URL＋上述官方入口一行，拍定件照常詢問是否停追。
- **群組追蹤變體**（一次盯一批標的，如正常銷售報告法拍章的 N 件）＝單一 watch 腳本＋單一 cron job：state.json 以 lot 為鍵、history 逐件 append，schedule 與單件制相同（一日兩班、變更才發）。**建立 cron 前先手動跑一次腳本**——首次執行靜默存基線，排程首班才不會把全部標的當變更轟頻道。
- ⚠ 來源頁 404／下架＝結案訊號，不是「無變更」：標的拍定/撤銷後來源頁被刪，watcher 解析不出欄位會退化成固定 sig（如 {"note":"layout"}）並永遠判為不變，靜默漏掉結案。凡 sig 為 layout/note 類降級狀態的件，必須手動走「結果有了嗎」查證鏈（fapatong /results＋ToEstate selling＋ агрегатор 頁下架）確認狀態，結案後把 state 該件標 closed:true 並寫入拍定價，避免殭屍 sig。104透明房訊 /Sales 頁下架後是 JS 渲染的「此物件不存在」（curl 抓只有空壳，要 browser 才看得到）；web_search SERP 摘要是開標前的快取快照（仍標「目前拍次」），絕不可當現況引用。
- 1108B/C 擴充（11-10）：行政執行署「金拍」件不在法院 aomp109 系統，案號格式如「115北金職二字第090號」（court 欄＝行政執行署、拍賣地點＝北金拍賣中心），官方查詢站＝tpkonsale.moj.gov.tw；狀態詞與法院不同（待標中/得標）正規化要收兩套詞。找案入口實測：web_search「門牌全稱 法拍」SERP 直出 uhomes/104 詳情 id 最可靠（1108B 14769、1108C 14740 皆如此命中）；housetw /api/search.json 對法拍地址回空、treelazy 區域列表不一定收錄（民權案不在中山 list）——不可據單一來源缺席就判定無此案。透明房訊 FHouse 區列表頁（house-info.com.tw/FHouse/{區}區法拍屋.htm）以 ### 分隔、欄序＝日期/道路段層級地址(無巷號!)/底價，須 ?no=2..4 分頁、地址匹配只到路段；uhomes 詳情頁可抽 開標結果/拍次/開標日/公告底價/點交(固定)/保證金。現成：watch_048892.py（北院法拍、uhomes+treelazy）、watch_jin90.py（金拍、uhomes+house-info）。

## 法拍清單×正常銷售區域報告的交互比對（法拍章）
- 比對池必須用 ToEstate **全量在售清單**（status=selling，含第一拍與持分件），禁止拿任務二交付清單/md 交集——任務二輸出已按拍次/產權/價格預篩，是子集：拿它比對會漏抓多數法拍件，且「是否符合產權」結論變成循環論證（實測任務二台北市 14 件 vs 全量在售 34 件）。
- 任務二 raw 快取 `~/.hermes/data/auction_raw/<市>_house.json` 的 items 已帶 lat/lng，可直接與目標區域多邊形疊加免再 geocode；缺座標者才退回地址 geocode。
- 交互比對結果「符合條件 0 件」是有效交付（誠實寫 0＋列區內全部命中件與排除原因），不得拿持分/超價件充數進主清單。
- **多邊形包含判定「全案 0 命中」必先看座標序**：頂點陣列 (lat,lng) 與 in_poly 點的 (x=lng,y=lat) 序不一致時每個點都在形外、靜默回 0 件毫無錯誤。交付任何 0/空結果前，先用一個已知在區內的點當 positive control 驗判定器；positive control 本身也須人工可驗證。
- 法拍公告土地持分欄顯示 ~99% 級高比例（如 99.2%）者仍非全部權利：報告加註「投標前以土地登記謄本與公告權利範圍欄為準」，清單 land_share 不得當 100% 採信（與上方權利範圍判定同紀律）。

## 拍定件價格分析（「為何被拍走」類任務）
- Ed 要「拍定價 vs 3km 內相似物件實價登錄＋待售比較、說明被拍走原因」時：交付必含完整拍次史表（各拍底價/日期/結果）、四层同型實價中位＋待售開價中位、底價折價深度、拍定溢價%，單價標明含車位/不含車位口徑。
- 已拍定件不在任何在售 API（ToEstate selling 不含已結案），仲介詳情頁 410 屬正常＝拍定即下架，勿重試硬抓；拍次史表直接從 `web_search「門牌全稱 法拍」` 的 SERP 摘要取（988house/twfapai/house-info 快取保留已拍定件全文：各拍底價＋結果、權狀坪含主建/附建/車位拆分、屋齡、點交、瑕疵備註），拍定價再以 treelazy 區域頁 `<市>/<區>`（requests 可直取 SSR 已拍定表：拍定日/標的/拍次/底價/成交價/比率）交叉驗證。
- 分母＝lvr-cache 季 zip（zipfile 直讀）內標的 3km 近三年同型成交中位；必須分四層口徑（全形式／同建物形態＋坪數帶／再限屋齡帶／再限頂層同層級）分開列，混算會同一定價又貴又便宜；待售基準＝最近一次 591 池快照（行政區欄是 `section_name`，`region_name` 是市名）。實登欄位格式陷阱（民國無分隔日期、中文樓層數字）與定位備援、解讀框架全在 `references/won-auction-analysis.md`。
- 反向任務「追蹤件下次會不會被拍走／成交機率」＝同引擎算 下次底價單價÷3km同型**近12月**中價，用自己追蹤案的拍定/流標樣本校準比率門檻帶（下拍底價＝前拍×80% 推估）；校準帶、在途件底價來源與回報格式見同檔 §4。

## Pitfalls
- 分頁式 HTML 抓取（法拍∕掛牌列表頁）：**空頁＝分頁到盡頭，正常收尾語意**；「連續 N 空頁」不是故障，不得計入熔斷∕降級計數（翻過盡頭照樣會連吃空頁，誤計會把正常收尾判成源故障）。熔斷∕降級只留給結構消失（列表節點整个不見＝改版）與傳輸失敗∕防爬訊號；兩者分成不同計數器，否則源改版會被收尾空頁稀釋、永遠觸發不了。
- 對照用正常銷售/土地掛牌池除 591 外必併掃信義房屋（Ed 11-19 規則；方法見 tw-property-listing-scan §信義房屋全量掃描正典）。
- 件數統計必去重：每案同時出現在「總價最低」表與「每坪單價」表（還分點交/不點交組），用 grep 數案號字串出現次數會翻倍（曾報 26 實為 13）。正確件數＝去重案號數；權威值＝report_gen 檔頭「納入房屋標的：…N件」宣言。任何回報件數（含轉給 Ed 的摘要）先用 set() 去重案號或直接採檔頭，禁止對 md 做行計數。
- pkill -f 會匹配到自己的命令列而自殺（kill 指令本身含目標腳本名→整個清理命令被 SIGKILL，後續指令遺失）——停背景掃描/鏈用 ps 取明確 PID 再 kill，或 bracket pattern（auction_[t]xn_scan）讓模式不匹配自身。
- 增量式 jsonl 管線：失敗狀態（no_addr/fetch_failed）也會被寫成「已處理」→ 修正解析器或規則後，必須先從 jsonl 刪掉該狀態的列再重跑，否則永遠不會重試。
- When looping counties to aggregate, pass the region explicitly into the normalizer — a closure over the loop tag variable mislabels every row with the last county.
- 背景完成通知可能是幽靈通知（11-03：收到一則 01:21『台北市 PIPELINE DONE』通知，但其 cwd=/tmp/mini-agent-suite/hermes-home 非本機環境、宣稱寫入的四檔與引用的日誌在本機全不存在、數字與正典管線輸出格式不符）。一律以 ~/purchase 當日檔案存在與否為準；缺檔就照步骤0重跑該市，勿採信通知內容的數字回報。
- 土地 is_full=false with land_share=1.0 is normal (is_full refers to the building); don't flag it as 持分.
