# 廠區距離爭議驗證（報告 km vs Google Maps 量測）

當 Ed 質疑報告的台積電距離與他在 Google Maps 量到的差距大——報告幾乎总是对的，问题在用户量的端点。验端点，不是验算式。

## 台積電廠實際位置（三源交叉：內政門牌庫 / OSM / Google pin）
- 22廠（F22 高雄廠）＝楠梓 後壁・宏南里 **園區北路1號**（原高煉廠區），約 **22.7105,120.3110**。OSM Fab22 P1–P5 多邊形、Google「台積電22廠北二哨」(22.7098/120.3094)、「台積電F22高雄廠」(22.7115/120.3107)、「P1辦公大樓」與 door.db「園區北路1號」(22.7059/120.3068) 全聚在此。
- 陷阱端點（非22廠）：楠梓舊園區工業路/中正路側（約 22.736,120.330）的「台積光電科技有限公司」等同名 POI，及舊園區質心 22.7283,120.3262。距真廠址約 2.6km，從左營側物件駕車剛好落 6–8km——用戶量的 8km 級數字多半落在這裡。

## 程序
1. 用存檔座標（targets json＋fab 中心）複算報告數字，先確認報告自洽。
2. 兩端點各以三個獨立源核對：door.db 門牌（doorlib.tm2_to_wgs 轉 WGS84）、OSM Overpass `name~台積電|TSMC` bbox 查詢、Google Maps place pin。
3. 定讞：Google 路線 門牌座標→已驗證的 Google pin 的**駕車**距離。Google 駕車 ≈ 報告直線 ×1.0–1.3 → 報告正確。
4. 回報時講明口徑（報告=直線 haversine，Google 路線=駕車），列同名候選點距離表，請用戶確認他點的兩個端點。

## Google Maps 瀏覽器 recipe
- 純文字 place 搜尋會依 session IP 定位、回傳其他縣市的點（實測「台積電22廠」回新竹廠）。必加視野錨定：`https://www.google.com/maps/search/<query>/@<lat>,<lng>,12z?hl=zh-TW`。
- 駕車路線：`https://www.google.com/maps/dir/<A>/<B>/data=!4m2!4m1!3e0?hl=zh-TW`（`!3e0`＝駕車；A/B 可直接給 lat,lng 座標字串）。
- 抽 pin 座標：`a[href*="/maps/place/"]` 的 href 含 `@lat,lng` 或 `!3d..!4d..`；place 名是 percent-encoded 且可能 malformed——decodeURIComponent 一律 try/except，否則整個 JS 收集迴圈拋例外回空。
- Google 對「台積電N廠」的文字解析即使在同一裝置也不穩（路線查詢目的地被解析到 275km 外的新竹同名廠）——驗證台積電廠一律用座標，勿用同名文字搜尋結果。
