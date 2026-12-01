# 最近捷運站直線距離 × 互動地圖交付

## 站座標正典檔（勿重建，先查檔）
- `~/CommonTasks/mrt/mrt_stations.csv`＝台北捷運 113 站 WGS84 座標，欄位 `station_id,name,lines,longitude,latitude`（station_id 如 BR01/R10 雙編碼取斜線後者作站號顯示；lines 轉乘線以＋串接；含環狀線西段與萬大線新站）。站名去「站」字為鍵。
- 來源與重建法：臺北市資料大平臺「捷運車站點位圖」GIS JSON（dataset `758e5ae0-e6ee-448b-81f5-316eb68a5ba7`，resource rid `a63e3278-9d10-4916-9f24-e5a4d78afb31`）＋路線站名 CSV（rid `e3c0e67f-5916-405f-ad9a-41f52a65c2d2`），平面座 EPSG:3826→4326 用 `pyproj.Transformer.from_crs('EPSG:3826','EPSG:4326',always_xy=True)`。
- **data.taipei 抓取紀律**：部分 dataset 的 `api/v1/dataset/<id>?scope=A` 回 records=0（資料在 resource 不在 records API）——正解＝抓 dataset 的 HTML 詳情頁、grep `rid=` 找 resource id，再 `api/frontstage/tpeod/dataset/resource.download?rid=<rid>` 直下。`gtfs.taipeimetro.gov.tw/tpemrt.zip` 無有效 headers，勿再試。
- 品質已與 OSM 交叉驗證（大安 6m／公館 70m／動物園 80m／台北車站 162m／淡水 175m）：百米級差異＝站體範圍或 OSM 節點掛台鐵體，屬正常，可作距離圓心。

## 最近站距離（報告欄位）
- 物件座標一律用掛牌實際座標（591 池 `latlng`／詳情頁內嵌 lat/lng），禁行政區中心近似。
- 平面近似逐站取最小：`dx=(lng-slng)*cos(radians(lat))*111320`、`dy=(lat-slat)*110540`，距離＝`hypot(dx,dy)` 取整公尺。
- 呈現格式：`最近捷運站：○○站｜直線距離約 N 公尺`；方法註必寫「為直線距離，非步行路線距離」；無座標件標『（無座標，無法計算）』不得靜默消失。

## 「標在 Google Map、點選展開細節」交付正典（兩檔並行）
一般 Google Maps 無法直接匯入自製 KML，單給 KML 不夠——同時交付：
1. **本地 Leaflet 互動 HTML**（雙擊即開、手機/電腦可用）：Leaflet 1.9.4 CDN（需上網），`L.circleMarker` 依章節分色（如公寓藍/電梯橘）、半徑按價格分級、popup 內展開該件完整細節（代碼、主題、開價、每坪、權狀、樓層屋齡、關鍵比率、最近捷運站＋距離、591 掛牌頁連結、Google Maps 深連結）＋右上角 layer control 可開關站點圖層、`fitBounds` 收所有物件。資料以 JSON 直接嵌檔、自帶側欄清單與搜尋框。
2. **KML 檔**（Google My Maps 匯入）：`mymaps.google.com`→建立新地圖→「匯入」；每個 Placemark 帶 ExtendedData（SimpleData 全欄位）＋資料夾分色（StyleMap 用 `color=ff0000ff` 藍／`ff0070c0` 橘類 BGR hex）＋`BalloonStyle` 內 `$[欄位/name]` 展開模板——匯入後點 marker 氣球即展開細節，與 HTML popup 同內容。交付時明確告知匯入入口路徑。
3. 每件另附單件深連結 `https://www.google.com/maps?q=<lat>,<lng>`（HTML popup 與 KML 气球內都放）。
- 產生器範本：`~/Task5/scripts/t5a/t5a3_map.py`（讀物件 json＋站 CSV → HTML＋KML 一把產）。
- **坑：模板含 CSS/JS 時禁用 Python `%` 格式化**（`width:100%`、`50%` 觸發 `ValueError: unsupported format character`）——HTML/JS/KML 模板一律用 token 替換（`html.replace('__ROWS__', rows_json)`）。
- 驗收：瀏覽器開 `file://` HTML 查 `.leaflet-marker-icon` 數＝件數、`.leaflet-tile-loaded`>0、click 首個 marker 後 `.leaflet-popup-content` 含目標代碼；KML 驗 placemark 數＝件數且本機座標可被 simplekml ElementTree 解析（parse 時先 pop xmlns）。
