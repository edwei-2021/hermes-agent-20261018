---
name: tw-urban-renewal-research
description: Use when screening Taipei apartments for renewal potential.
version: 0.1.0
author: Ed Wei, Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [taipei, urban-renewal, property, web-scraping, data-pool]
    related_skills: [tw-property-listing-scan, tw-property-valuation, tw-auction-property-scan]
---

# Taipei Urban-Renewal Research（台北市公寓都更研究與來源 pool）

Task class: shortlist Taipei older apartments likely in/near urban renewal (都更), maintain the Reference-sites info pool, and produce evidence-tiered reports for Ed.

## When to Use

- Screening Taipei apartments for 都更 probability or already-in-process cases.
- 單件掛牌研究（「研究這件附近屋價/租金/未來都更可能性」）→ 見『單址快速判定』節，勿跑五軌全量管線。
- Building or refreshing the Reference-sites (R01–R30 / E01–E05) download pool at `/mnt/d/h-data/ur-pool`.
- Joining a 591 listing pool against 更新地區 / 海砂屋 / 案件 evidence sources.
- Don't use for: normal-sale price scanning (tw-property-listing-scan) or auction scans (tw-auction-property-scan) with no renewal angle.

## Standing rules

- Ed's default doc contract (until he changes it): total purchase price TWD 15M–32M inclusive; 10-yr+ holding, self-use or rent during delays; document weights are RESEARCH PRIORITY, not completion probability; a missing public case is `pending`, never a disqualifier; partial address match = `location lead`, never claim exact hit; keep `publicly active case` / `designated area without verified case` / `hypothetical future site` distinct.
- Ed's delivery prefs: reports in 繁體中文 lists, one item per line, clickable links, no tables in txt deliverables, PDF via reportlab only under hermes toolchain Python (system python3 for all fetching/requests scripts).
- Pool root: `/mnt/d/h-data/ur-pool` (symlink `~/Task6/pool`). Data pools: update-only, never delete (ask Ed first if >large or >1 month idle).
- **新鮮度閘（Ed 11-14 指令：任務一律用最新資料）**：任何任務動工前先查 `~/.hermes/data/pool_registry.json`（各池 vintage/status/使用規則）；STALE 池只供歷史參考、結論須覆核池覆核後才可引用。看門狗 cron `ur-lvr-pool-fresh-watch`（每月1日09:00，no_agent 腳本 `~/.hermes/scripts/ur_fresh_watch.sh`）偵測 uro.gov.taipei 更新地區頁附件清單 hash 與 lvr-cache 最新季變更→TG Home。新公告發布時：下載進 UA115 池、重跑 `~/Task5/data/p1114c/parse_ua115.py`、更新 registry。
- Every run: `~/.hermes/scripts/runlog.sh "都更pool下載" start/end`.
- 抓不下來必須回報：each unfetchable source gets a named reason (paywall / dynamic form / needs API key / SPA) — never silently skipped.
- 逐條線索可查核（Ed 反复要求「請提供參考資料檔案，來源URL，必須讓用戶可查核」）：報告中每一條分級宣稱（核定案/更新地區/文字紀錄）必須能回溯到 本機檔案絕對路徑＋可點擊原始 URL（非報告文字自證）。交付分級報告時主動產出「線索證據附錄」（所有有線索標的逐件逐條列來源），不要等逐案追問。591 備註內「有在談都更」類文字＝業者銷售文案，一律標註為非官方訊號、不計入五軌命中，並建議向仲介要報件字號＋以 gis.uro.taipei/r_progress.aspx 逐址覆核。
- 非官方文字 vs 官方軌道：用戶引用報告內某句來追問時，先回溯該句的資料欄位來源（tiered JSON 的 case_hits/case_near/ua_hits/txt_hits/rmk），用原始檔與 URL 回答；用戶報出清單中不存在的編號時，grep 全部任務資料＋591 開頁驗證後如實回報查無並請其確認號碼，勿猜測對應件。

## Pool maintenance procedure

1. Inventory all Reference IDs (R01–R30, E01–E05 in Ed's workflow docs) into a (ref, tag, url) list — see `references/taipei-ur-sources.md` for the catalog and which sources are static vs dynamic.
1a. ALT01 國土署核定案件 crawl (bulk substitute for login-gated R02/R03): `https://twur.nlma.gov.tw/zh/urban/{rebuild,renovate}/0?page=N`, ~10 rows/page; total pages = MAX of all `page=(\d+)` matches in the list HTML — `re.search` first match is always page=1 and silently yields a green-looking 1-page crawl. curl gets refused with an empty body — use requests + browser UA + `verify=False`. Keyword search endpoint `/zh/search?search_id=2` for per-case checks. Script `~/Task6/scripts/ur_alt01.py` → `POOL/ALT01_國土署核定案件/`.
2. Phase 1 (fast, foreground): single pages + entry points → save raw HTML per `POOL/<ref>/<tag>.html`, append every URL to `POOL/manifest.csv` (columns: ref,tag,url,status,ctype,bytes,path,err). Sleep ~0.7s between hits; `verify=False` with warnings silenced (several gov hosts have incomplete TLS chains) using system `python3` (requests lives there, NOT hermes toolchain python).
3. Phase 2 (background, long): for list pages crawl pagination + attachments. gov.taipei-family CMS: list = `News.aspx?n=..&sms=..` paginate `&page=N`; urljoin EVERY href against the page URL (list links are relative with no leading `/` — prefixing only `/` paths silently drops all items, 0 found, no error), dedupe by full URL, stop when a page adds no new `News_Content.aspx?` links (pages past the end duplicate page 1; some lists are small curated sets, e.g. R05 ≈19 items total). Name saved detail files from the `s` query param parsed via `parse_qs(urlparse(u).query)['s']` — NEVER regex `s=([0-9A-F]+)`, which also matches inside `sms=` and silently overwrites every page into one file while the crawl looks green; after any list crawl, compare directory file count against links found. Detail pages: save HTML then download hrefs matching `dltfile|DownloadFile|www-ws.*Upload.*\.(pdf|zip|xls|doc|kmz)|Content_GetFile`. SPA/map sites (都更審議地圖、地政雲、分區查詢): save entry HTML + regex-extract WMTS/WMS/FeatureServer/api endpoints into `endpoints.txt`; never crawl tiles.
4. ASP.NET query apps (gis.uro.taipei): empty-criteria VIEWSTATE postback returns the shell form, NOT a data dump — their data rides `ashx/*.ashx` endpoints (getSectionList/getUpdQuery, recorded in `endpoints.txt`) which are login-session gated. Treat R02/R03 as per-item form queries only; never claim a bulk dump from them — ALT01 (step 1a) is the bulk replacement.
5. Dynamic-but-already-cached sources: write a pointer file into the pool instead of re-fetching (e.g. 實價登錄 → `/mnt/d/h-data/lvr-cache/season/*.zip` canonical, list Taipei csv names into `R15/lvr_zip_contents.txt`).
6. Verify: `du -sh` pool + count rows in manifest per ref; compare against inventory; report per-site file counts and the failure list to Ed.
7. Scripts persist at `~/Task6/scripts/ur_p1.py`…`ur_p5.py` (P1 entry pages, P2 lists+attachments, P3 endpoint probes/fetch fixes, P4–P5 re-crawl fixes) — rerun/edit these rather than rewriting; they are idempotent-append into manifest. R05 case article pages carry no attachments (drawings live in R04 minutes) — expect zero attachment files there.

## Known non-fetchables & substitutes (record, don't re-probe from scratch)

Before declaring any source blocked, DNS-check it (`socket.gethostbyname`): NXDOMAIN = wrong/guessed hostname (easy to invent nonexistent .gov.tw subdomains) → find the real official domain via web_search; only ConnectionError/timeout counts as unreachable. For upstream-dead PDFs, try the Wayback availability API (`http://archive.org/wayback/available?url=…`) before logging them as lost.

- R14 電子謄本系統: paid per-page application → store entry page only. Bulk substitute = 持分率 estimation from same-building 實登 records; pay for epaper only for top-ranked candidates.
- data.taipei `/api/v1/dataset`: 404 without registered `sk` → store portal home + api_alt probes; do not hardcode keys. City GIS layers instead via arcgiserv.gov.taipei REST catalog `/server/rest/services?f=json` (folders → services: 地籍 G97_A_LNPAR_P, 公有土地 G97_A_LNPUBLCLAND_P, 門牌 HOUSENO).
- R29 建照影像 (img2.gov.taipei/F100): returns ~1KB JS shell; real query is a POST form — entry-only unless a specific query is needed.
- R13/R07–R10 文資/地圖 SPA: interactive apps; entry HTML + endpoints.txt is the pool deliverable.
- 實價登錄 lvr list page is dynamic — canonical data is the lvr-cache season zips (12 seasons, Taipei files inside each zip).
- zonemap.taipei.gov.tw geoserver WMS (both :8080 and https): network-unreachable; get zoning layers via arcgiserv.gov.taipei REST instead (see R08 endpoints.txt).
- R12: a handful (~10) of its listed PDFs are dead upstream (404) — log and move on.
- R07 report-file API `UddDelibNewCogReport/api/UploadFile` needs the EXACT url-encoded filename per caseid+kind (wrong name → 403); it is a per-case fetch path, not a bulk listing endpoint.

## Evidence tiers for screening (strong → weak)

1. Active/approved case. Bulk-join FIRST against ALT01 國土署全国核定案件表 (twur.nlma.gov.tw — case names embed 段＋小地號, joins directly against parcel/listing pools; see Pool maintenance 1a), then uro.gov case pages (R04/R05). gis.uro R02/R03 per-item form queries serve only progress-stage verification of shortlisted cases.
2. Located inside a 公告更新地區 (93 處 115年公告; boundary figures = area01–07 PDFs, coordinate containment needs Taipei GIS/WMTS, figures are not coordinate files). **115正版文字池＝`/mnt/d/h-data/ur-pool/UA115_修訂115第一階段/`**（公告/計畫書/中山區計畫圖/ua115_p1_areas.json＝32處修訂對照，含中山-7建啤段26.93ha；來源 uro.gov.taipei cp.aspx?n=3C7DB2F1081E962B&s=10BABB411EC728C6）。⚠115修訂同時**廢止部分既有更新地區**——引用任何舊划設案作現況宣稱前，先對本池確認未被廢止。公告PDF為掃描圖面無文字層。
3. 海砂屋/紅黃單列管 address match (cmo.gov.taipei list, per-case PDFs contain addresses — parse and join by door address against listing pool).
4. 整合型/意願調查/公開展覽 news + case-name keyword searches (R25 中央社, R18/R05 attachments).
5. Building age / contiguous old blocks / 容積 bonus conditions (基地面積 threshold estimable via 更新門檻估算網 R08 — dynamic, verify manually).

Screen the whole 591 listing pool with tiers 1–3 first (cheap joins); only shortlist members get per-case ASP.NET/form deep queries — per-item cost is the constraint.

## Per-target renewal join pipeline (共同任務1110A canonical, `~/共同任務1110A/`)

Five-track join of a listing pool (needs per-target lat/lng — from 591 detail pages, never district centroids):
1. `scripts/ur_1110a.py` — point-query 地段小段號 from `https://www.historygis.udd.gov.taipei/arcgis/rest/services` (Urban 地籍段圖層); polygon containment against 332 更新地區 polygons from `UrbanPlan2/PlanTheme/MapServer/0/query` (paged full download once → `data/ua_polygons.json`); ALT01 case join by 段＋小段.
2. `scripts/ur_txt.py` — extract R04/R12 PDF text to JSONL (`pypdf`, hermes toolchain python; full corpus ≈1,210 R04 + 66 R12 files).
3. `scripts/ur_match.py` — road+alley text match against corpora. `road_of` MUST strip `市(.{1,3}區)` before extracting road and use a CJK class NOT containing 市/區 — a naive class silently collapses every address to 「台北」 and the track returns 0 hits with no error.
4. Tier (conservative wording mandatory): S=核定案建築名==591社區名; A=同段同小段核定案 (must say 「需謄本確認是否屬等N筆地號」); B=polygon 內公告更新地區 (cite PLANDES+PROJNUM, 7599 caveat); C=巷級文件紀錄; D=段級周邊活動 (風氣參考、直接關聯未證實); E=五軌未命中=pending (≠不會都更; 屋齡≥30 加註危老資格).
- ALT01 case-name 段 extraction: strip `^台北市…區` prefix FIRST — otherwise the regex eats 「湖區」/「港區」 as segment prefix and every join returns 0 (green-looking, silent).
- Report integration into 任務5A: `~/Task5/scripts/t5a/t5a_pdf3.py` `ur_para()` reads `~/共同任務1110A/data/1110a_tiered.json` (keyed by 591 id; auction pseudo-id `AUC<id>`) and appends a green 都更狀態 line + clickable source links per item. 對照池 `cases.json`/`rents.json` 鍵＝裸 str(591 id)，不是報告編號（查 `5A-<id>` 先剝前綴，整批 0 命中先疑鍵式不是先下結論查無）。
- **分級管線重跑會覆蓋已交付分級**：當前的 ur_1110a.py／ur_match.py 不含人工複核期的擴充證據，重跑 tiered 會使 A/B/C/D 塌回 E（分母全滅、looks-green）。任務5A 增件**不需要**重跑 tiering——只需增量補 cases/rents（只跑不在既有鍵集合的新 id）＋重跑 t5a_pdf3.py。必要重跑 ur_1110a/ur_match 前必 `cp 1110a_tiered.json 1110a_tiered_prev.json`，跑後比對 tier Counter；確認退化則存 bad 版為 `*_rerun_bad.json`、還原 prev 後只重跑 ur_report.py（分級正典＝經人工覆核的 prev 檔，非腳本可再生之物）。
- Verify per-item links by counting `/Annots → /A → /URI` in the PDF — reportlab `<link>` labels hide the URL from text extraction, so grepping extracted text for domains returns a false 0.

### 線索證據附錄（範本 `~/共同任務1110A/scripts/ur_evidence.py`）
對 tiered JSON 全 population（A/B/C/D 每件有任一线索者）逐條輸出 案件名/核定日/實施者/匹配層級＋本機檔＋原始連結，reportlab 版式同 ur_report.py：
- ALT01 案件→來源頁索引：逐頁 `html.unescape` 後以正規化案件名（去空白/括號、臺→台，前 16 字）做子串掃描 archive HTML，映射到 `https://twur.nlma.gov.tw/zh/urban/{rebuild,renovate}/0?page=N`（頁碼取檔名 `_p\d+`）——tiered JSON 只存案件名不存頁碼，用戶要「原網頁」就得現掃建索引，比對必用正規化後字串否則全 miss。
- 核定案線索欄位差異：`case_hits`（同小段命中）無 `lv` 鍵、`case_near`（段級線索）有——用 `c.get('lv', '同段同小段')`，直接下標 KeyError。
- 更新地區線索給用戶的直接驗證連結＝ArcGIS 屬性查詢 `.../UrbanPlan2/PlanTheme/MapServer/0/query?where=PROJNUM%3D%27<案號>%27&outFields=*&f=html`（`f=html` 瀏覽器可直接讀，比 f=json 或只給 UPIS 入口更可查核）＋UPIS viewer 入口做視覺確認；polygon 屬性欄位 PROJNUM/PLANDES/PLANDATE/PLANLEV 即 B 級宣稱的正身，引用 B 級必附案號與這組欄位。
- 陷阱：ua_hits 的 PLANDATE 是 ArcGIS epoch 毫秒 int（非字串），`[:10]` 切片即 TypeError——isinstance int 時 `datetime.fromtimestamp(v/1000, UTC)`；文字線索的原始 URL 從 `POOL/manifest.csv` 以 path 欄反查 url 欄（本機路徑用戶打不開，市府原始 Attachment URL 才達標）。

## 單址快速判定（單件掛牌「未來都更可能性」，免跑全量管線）

四項檢查全部本機＋一發 web_search，數分鐘可完成；五軌管線（上一節）只服務批量池，單址勿重跑：
1. **pin→段小段號**：`https://www.historygis.udd.gov.taipei/arcgis/rest/services/Urban/Land/MapServer/{lid}/query?geometry=<lng>%2C<lat>&geometryType=esriGeometryPoint&inSR=4326&outSR=4326&f=json`，lid 依序試 3,2,1,0 取首个有段名的 feature；再以中心＋8向×~700m 網格各查一次——既驗證 pin 與地址街廓一致，也取得周邊段清單（後續逐段對帳用）。
2. **更新地區包含**：`~/共同任務1110A/data/ua_polygons.json`（332 多邊形）已標 **STALE**（110/111年舊版，缺115修訂93處、且其中部分地區已被115修訂廢止；來源端 historygis UrbanPlan2/PlanTheme/0 圖層本身同樣未更新，伺服器端重抓無效）——僅可做歷史參考，禁止單獨作含括判定。正典三步：(a) 115正版池 `/mnt/d/h-data/ur-pool/UA115_修訂115第一階段/ua115_p1_areas.json` 查該區有無修訂案與面積，(b) 都更處審議平台路名查詢（見 2a），(c) 115計畫圖（該池各區 PDF 或 uro 更新地區範圍圖頁）核對界線；polygon 命中僅可寫「舊版圖資顯示位於X地區，經115覆核仍有效」，polygon 未命中＋(a)(b) 命中＝以115為準。
2a. **都更處審議平台巷級覆核（正典流程）**：`https://gis.uro.taipei/R_progress.aspx` → `input[name=search_Project]` radios[2].click()（依道路路名）→ 填 `#top_road_name`/`#top_lane` → `#btn_search_top`。顯示結果後表單即消失，第二巷必重載頁面再做。⚠清單列的是該巷口「交叉路口附近」案件＝鄰接線索，非含括判定；是否在本單元/地區界內须以計畫圖（uro.gov.taipei 更新地區範圍圖／公告計畫圖）核對，不得把清單命中當成「在更新地區內」，反之鄰段有核准案也不得說「從未立案」。
3. **核定案**：以段名（例 `正義段二小段`）grep ALT01 文字池 `/mnt/d/h-data/ur-pool/ALT01_國土署核定案件/{rebuild,renovate}/*.html`，再以路名/巷名 grep 一次案件名文字（抓未登段名的案子）。⚠ALT01 池有覆蓋缺口（實例：103434 中山區正義段二小段315地號等9筆核准案 0 命中）——兩輪 grep 皆 0 時措辭只能寫「本地池無紀錄，經審議平台覆核為准」，宣稱「從未立案」前必須跑 2a 平台查詢。
4. **巷級新聞/官方採買**：web_search `"<路名+巷名>" OR "<段名>" 都更 OR 危老 OR 重建 OR 採買`。
- 結論措辭：四軌未命中＝「都更可能性低」，只保留危老路線（屋齡資格＋需全棟100%同意，難度極高）；周邊相鄰段有成案活動時須明寫「属相鄰街廓、不會延燒至本街廓」，不得沾光計入（逐條線索紀律不變）。
- 用戶上傳都更案件 PDF（www-ws.gov.taipei `.../MMO/uro/<區>B09xx.pdf` 命名＝都更處公告計畫書圖**掃描檔**，無文字層）：本機無 tesseract，別假設可全文抽取；走「案件編號→審議平台/國土署 twur 案件頁」取文字資料，含括判定請用戶對計畫圖確認或找同案矢量版。
- 單件常同時要「附近屋價及租金」：lvr 季檔×DoorDB 門牌級 join、2km 同型中位分母與逐筆案例引用沿用 tw-property-listing-scan 既有口徑（含 unit_guard）；收益型標的另算報酬率＝格局房數×套房行情 对照 整層同坪中位，套房化premium 找同巷整棟實例佐證。

## Verification

- manifest.csv has one row per (ref,tag) in the inventory; every non-200 row has a non-empty err.
- Failure report to Ed covers every source with zero files, each with a reason class.
