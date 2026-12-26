# 台灣地址離線 Geocoding：內政部門牌資料庫（Ed 11-01 定案，取代 Nominatim/Photon）

## 資料源
- 內政部門牌地址資料庫開放資料（GBX 月版）：`https://areas.moi.gov.tw/urlmall/index.aspx?url=7a35548a` → 各縣市 zip（CSV，162+ 欄）。高雄 115.06 版 111萬筆、台南 114.10 版 102萬筆。
- 存放 `/mnt/d/h-data/geo/moi_doorplate/<市>-<ver>/`（大檔勿放 home 碟）。欄位用 index 定位：city/dist/road/road_all/lan(巷)/lane(弄)/nong(農)xiang/nong/lane_no/hao/lng/lat（WGS84）。
- 台南 CSV 無『段』欄——段名內嵌於 road（如『善化段』），比對時用全地址 regex 解析，勿假設欄位結構。

## 索引結構（build_door.py → doorlib.py）
三層 hash：①門牌級 key=(city,dist,路名去段,巷,弄,農,號full) ②巷弄級 key=(city,dist,路,巷,弄,農) ③道路級 key=(city,dist,路)。value=(lat,lng,count)。路名去段字（一段/二段…）後比對。`DoorDB.geo(全地址)` 依序降級 門牌→巷→弄→農→道路質心，回傳 (lat,lng,level)。
- 地址解析 regex 要處理全形數字（先正規化）、`XX路221巷21弄30號`、`XX路82巷21之8號`（lane_no 可能是『21之8』）、農X區。
- 591 詳情 zAddress 常只到巷（藏門牌）→ 門牌級命中率約 15%；這不是 bug。

## 精度階梯（報告必須揭露用到的層級）
門牌=數十米｜巷弄質心=±100–200m（標≈）｜道路質心=±1–2km（標≈）｜無法定位=顯示『同區』勿謊報。

## 591 pin 互校規則（select3a.target_coord）
1. 門牌級命中 → 一定用官方坐標。
2. 退到巷/道路級時與 591 pin 互校：Δ>1km → pin 插錯，改用官方質心（標『質心(揪錯pin)』）；Δ≤1km → 用 pin（地圖釘通常釘在實際建築，比質心準）。
3. 無 pin 才用質心。

## 六都門牌全量開放資料與「某路段所有巷＋每個門牌座標」類任務
- **coverage 先行**：自建 door.db 只收高雄(64)/台南(67) 兩都市代碼——臺北市地址在 door.db 查無屬正常，勿誤判資料壞。其他縣市找各市政府門牌位置數值資料（每月更新、含 TWD97 TM2 座標、巷/弄/號欄齊全），這是「全量門牌」類需求唯一正典（lvr/SERP 都不全）。
- 臺北市正典＝data.taipei「臺北市門牌位置數值資料」（~116萬筆/119MB，欄：省市代碼/鄉鎮市區代碼/村里/鄰/街路段/地區/巷/弄/號/橫座標/縱座標；座標 EPSG:3826＝TWD97 TM2 121）。大檔落 /mnt/d/h-data/geo/。
- **data.taipei 下載接線（API 端點常 404，走 HTML 抽 rid）**：`curl https://data.taipei/dataset/detail?id=<uuid>` → `grep -o 'rid=[a-f0-9-]*'` 取資源 id → `curl https://data.taipei/api/frontstage/tpeod/dataset/resource.download?rid=<rid>`。`frontstage/tpeod/dataset/detail(.json)` 與 data.gov.tw 舊 API 皆 404，勿再試。
- 解析坑：號欄含全形數字（先 unicodedata.NFKC＋去空白）；**一樓層一列**（『91號二樓』與『91號』同座標）→ 取 `^(\d+(?:之\d+)?)號` 基號、以 (區,巷,弄,基號) 去重才是「門牌」單位，否則計數膨脹 5–6 倍；街路段欄自帶段名（『忠孝東路五段』為獨立值，忠孝東路各段互不混）。
- 座標轉換必用 pyproj `EPSG:3826→4326`；系統 python3 無 pyproj，裝進 Hermes uv toolchain 直譯器（`~/.hermes/tools/python-*/bin/python3 -m pip install pyproj`）與 PDF 套件同軌。door_geo.py 無 pyproj 時故意硬失敗——勿改走級數備援（曾偏南 600m 潛伏數月）。
- 交付形態（Ed 此類請求）：明細 CSV（行政區/巷/弄/門牌號/WGS84 緯經/TWD97/村里鄰，依巷道號排序、UTF-8-SIG）＋ KML（按 區→巷 資料夾分組，可開 Google Earth/My Maps），並報每巷門牌數清單。

## 廠區錨點（禁园区中心/行政區中心）
OSM Overpass `nwr[craft=semiconductor]` / name~台積電 取廠區多邊形質心：14廠（善化，與南科北路一段1號登記地互驗 Δ0.5km）、18廠（安定）、22廠（楠梓園區）。每筆距離必附廠名。

## 任務3A 報告格式定案（report3a.py v2，LINE/markdown 可渲染）
- **每個表格區塊前必留一個空行**，且欄數與分隔行一致（lint：'|' 開頭行的前一行須為空或另一 '|'；表頭欄數=分隔行欄數）。
- 地址欄：`|`→`／`、全形數字→半形、臺→台、整层→整層等簡體轉正。
- A 組表不列『距廠km』欄；B 組列（含廠名＋放寬備註）。
- 實價表：總價統一**萬**（原始資料是元）；排名**以與標的距離為主序**（同路段只是標籤，不是排序鍵）。
- 出租表：排序鍵＝房型匹配（整層/套房 penalty）→ 距離 → 坪數差；(路段,租金,坪數) 去重；末尾加『平均每坪租金→標的推算月收＋報酬率』行。

## 交付
`hermes send` 附件只有 Telegram 支援：`hermes send -t telegram "[[as_document]] MEDIA:/path.md"`；LINE 不支援 MEDIA 附件（CLI 層拒絕）→ 報告檔送 TG＋LINE 群發文字通知與本機路徑。
