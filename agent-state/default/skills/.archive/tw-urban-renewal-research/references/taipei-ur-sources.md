# Taipei UR Reference Sites Catalog (R01–R30, E01–E05)

Access class: STATIC = plain HTML/PDF fetchable; LIST = paginated CMS crawl + attachments; DYNAMIC = app/form, store entry + endpoints; PAID/KEY = cannot bulk.

| ID | Source | URL pattern | Class | Notes |
|---|---|---|---|---|
| R01 | 都更審議平台入口 | https://gis.uro.taipei/ | DYNAMIC | ASP.NET |
| R02 | 案件進度查詢 | https://gis.uro.taipei/r_progress.aspx | DYNAMIC | data via ashx endpoints, login-gated; no bulk dump |
| R03 | 自劃單元案件查詢 | https://gis.uro.taipei/ua_frmEasyQuery.aspx | DYNAMIC | same (getUpdQuery.ashx login-gated) |
| R04 | 審議會議程及紀錄 | uro.gov.taipei/cp.aspx?n=BB5DBFD036524472 | LIST | links to News_Content + dltfile PDFs |
| R05 | 公辦都更案件列表 | uro.gov.taipei/News.aspx?n=E610C53B71AA15CA&sms=28D96A39D4881924 | LIST | ≈19 curated items, &page=N does NOT paginate; case pages are text-only (drawings in R04) |
| R06 | 更新地區公告(93處) | www.gov.taipei News s=2702403D18C5C308 + hub uro.gov.taipei/cp.aspx?n=3C7DB2F1081E962B | STATIC+attach | area01–07 範圍圖 PDF on www-ws.gov.taipei; figures not coordinate files |
| R07 | 都更審議地圖 | bim.udd.gov.taipei/UDDPlanMap/ | DYNAMIC | endpoints.txt incl. report-PDF API gis.udd.gov.taipei/UddDelibNewCogReport/api/UploadFile?caseid&kind&filename (exact url-encoded filename required) |
| R08 | 更新門檻估算網 | cloud.land.gov.taipei/urland/urban.html | DYNAMIC | 容積/門檻 calc; backend arcgiserv.gov.taipei/server/rest/services f=json reachable (公有土地/地籍 WMTS) |
| R09 | 分區查詢 | zone.udd.gov.taipei/ | DYNAMIC | its geoserver (zonemap…:8080/https) unreachable — use R08 arcgiserv |
| R10 | 地政雲 | cloud.land.gov.taipei/cloud/map/ | DYNAMIC | parcel lookup by 段小地號 |
| R11 | 建照/使用執照入口 | www.gov.taipei News s=F93E0A16728C7234 | STATIC | entry page |
| R12 | 海砂屋紅黃單列管名單 | cmo.gov.taipei/cp.aspx?n=4B7B63655A6565E9 | STATIC+attach | many www-ws Upload relfile .pdf, per-case w/ addresses; ~10 dead upstream 404s |
| R13 | 歷史建築名錄 | nchdb.boch.gov.tw/ | DYNAMIC | SPA |
| R14 | 登記申請/電子謄本 | epaper.land.moi.gov.tw/Home/SNEpaperKind | PAID | entry only |
| R15 | 實價登錄 | lvr.land.moi.gov.tw | DYNAMIC | canonical raw = /mnt/d/h-data/lvr-cache/season/*.zip (pointer file) |
| R16 | 實價登錄導覽 | olvr.land.moi.gov.tw/jsp/guide.jsp | STATIC | |
| R17 | 都更條例全文 | uract.nlma.gov.tw/rule/detail/1278 | STATIC | |
| R18 | 北市都更法規列表 | uro.gov.taipei/News.aspx?n=F511910B5A36351D&sms=234E13F5FE7D88EA | LIST | law attachments (pdf/doc/odt) |
| R19 | 都更FAQ | uro News s=7FF98C6ACD50C199 | STATIC | |
| R20 | 7599申請書表 | uro News s=4553574C52DC6453 (n=BB6B171E7164F2ED) | STATIC+attach | forms zip/pdf |
| R21 | 7599 FAQ | uro News s=E7A01C3EAB3DBC5D | STATIC | |
| R22 | 575案FAQ | uro News s=F951F6F63B489C6C | STATIC | |
| R23 | 5099案作業須知 | uro News s=E0946179F1CA1C47 (n=FDB0CAB1DD42E805) | STATIC | |
| R24 | 臺北市公開資料平台 | data.taipei | KEY | /api/v1/dataset 404 w/o sk; store home+api_alt probes |
| R25 | 中央社 | cna.com.tw | STATIC | news keyword searches |
| R26 | 591賣屋 | sale.591.com.tw | STATIC entry | real scanning via tw-property-listing-scan |
| R27 | 信義房屋 | sinyi.com.tw/buy | STATIC entry | |
| R28 | 永慶房屋 | buy.yungching.com.tw | STATIC entry | |
| R29 | 建照影像查詢 | img2.gov.taipei/F100/F100.aspx | DYNAMIC | 1KB JS shell |
| R30 | 招商資訊網 | pppproject.gov.taipei | STATIC | |
| ALT01 | 國土署都更入口網·核定案件全量 | twur.nlma.gov.tw/zh/urban/rebuild/0?page=N (+ renovate; 核定重建≈117頁/整建維護≈16頁) | LIST | 全國核定案，案件名含段＋小地號＋實施者；R02/R03 的整批替代；curl 回空 body，須 requests+UA；總頁數取 page= 最大值；公告/書表在 /zh/announcement/、/zh/download/ |
| E01 | 芝山站東側案 | uro News s=F35451CB8A277E83 | STATIC | |
| E02 | 新興國中南側案 | uro News s=7056DE8660EA2AD4 | STATIC | |
| E03 | 歷史成交案例 | price.988house.com/detail/4199213 | STATIC | |
| E04 | listing 7381MN | sinyi.com.tw/buy/house/7381MN | STATIC | |
| E05 | listing 7433BD | sinyi.com.tw/buy/house/7433BD | STATIC | |

Ed's workflow/rubric docs (100-point rubric, status vocabulary) arrive as Telegram attachments cached under `~/.hermes/cache/documents/` (volatile — ask Ed to resend if gone). Core status vocabulary: `publicly active case` / `designated area without verified case` / `hypothetical future site` / `location lead` / `pending`.

## Live GIS endpoints validated 2026-11-10 (for per-target joins)
- historygis root: `https://www.historygis.udd.gov.taipei/arcgis/rest/services?f=json` (feeds UPIS).
- 更新地區範圍 polygons: `UrbanPlan2/PlanTheme/MapServer/0` — 332 feats, fields PLANDES/PROJNUM/PLANLEV; full pull via paged `where=1=1&outSR=4326&returnGeometry=true`.
- 地段小段號: Urban/Land layer point query per target lat/lng.
- UPIS map entry (report link): `https://webgis.udd.gov.taipei/upis_v2/`.
- arcgiserv.gov.taipei root has NO renewal vector — don't re-probe its UD/CA/IC/SO folders for 都更 layers.
- ALT01 per-case keyword search: `https://twur.nlma.gov.tw/zh/search?search_id=2`.
