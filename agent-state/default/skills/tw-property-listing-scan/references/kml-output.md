# 掛牌資料輸出 KML（Google Earth / My Maps）

需求形態：報告的銷售／出租兩部分各出一個獨立 .kml；每筆 Placemark 除報告原有欄位外必含「每坪單價」與「每坪單價排行次序」；交付用 MEDIA: 路徑。

## 排行與配色規範
- 每坪單價＝總價萬／權狀坪（永慶用建坪、PTT 用坪欄；缺坪退回列表坪），round 1 位；缺總價或缺坪者標「無法排」不入排名。
- 排行＝同檔內跨來源（591＋信義＋…）同池排序，1＝每坪最低；并列依距離升序定前後。
- 圖釘：第 1-10 名用編號圖釘 `http://maps.google.com/mapfiles/kml/paddle/{n}.png`；其餘綠/黃/紅＝前 1/3、中、後 1/3（`grn/ylw/red-blank.png`）；另放中心點 placemark（blu-circle）。
- name 行精簡可掃：`#排名 每坪｜總價｜地址`；description 用 CDATA 放全欄位＋連結。

## 座標 join（最大坑：任務目錄 pin 檔不完整）
報告用 JSON（sale_591.json 等）多半不含 lat/lng；各任務目錄的 pin 快取（pin_591.jsonl／rent_pins.jsonl／sy_sale_detail.jsonl）只存部分筆——fetch 腳本從舊池種子檔載入 seed、再增量 append 到自己目錄。**join 座標必須把種子池一併 setdefault 併入，否則大批記錄會被誤判無座標**：
- 自任務：`pin_591.jsonl`、`nopin_591_sale.jsonl`（id→lat,lng）、`sy_sale_detail.jsonl`（'SY:'+code）、`rent_pins.jsonl`、`geo_nom.jsonl`（q→[lat,lng]）
- 種子舊池（Task5，只讀）：`~/Task5/data/t5a4/pin_cache.json`（dict id→[lat,lng]）、`~/Task5/data/t5a4/sy_detail_v2.jsonl`＋`sy_rent_detail_v2.jsonl`（信義 code→lat,lng）、`~/Task5/data/t5a4c/rent3k_pins.jsonl`、`~/Task5/data/t5a4c/geo3k_cache.json`（dict q→[lat,lng,src]，大量值是 [null,null,"fail"]，必擋掉 null 再用）
- 順序：本任務新 pin 檔優先 → 種子池 setdefault → 地址 geocode 快取回退（地址去「台北市」前綴、尾綴互相 endswith 配對）。
- 591 出租無 pin 者（nopin 檔）在報告已剔除，KML 天然不含，於交付訊息註明即可。

## 過濾口徑
KML 筆數必須等於文字報告各節件數：重跑報告同一過濾（距離≤RKM、樓層集合、下架剔除 det qztry、套房 keyword），不要直接吃資料池全量。

## 驗證（交付前必跑）
- `xml.etree` parse 通過；Placemark 數（減中心點）＝報告件數。
- 排名集合 min=1、max=N、無重複。
- 略過件（無座標）＝0；若非 0 先查是不是種子池沒併入，再考慮補抓詳情頁。

## 接進管線
範本 `~/Task1127A/scripts/kml1127a.py`（改路徑／過濾即可挪用他任務）產兩檔印 `MEDIA:` 行；pipeline 腳本以 `echo "$KMLOUT" | grep '^MEDIA:' | cut -d: -f2-` 逐檔 hermes send 群組。檔名帶日期。
