# 代辦（Ed 12-31 令：1231A 完成後處理）
鐵律：好不容易抓到的網頁資訊，必須完整儲存且可查詢。

## 症狀
- 掛牌列表池（L1 records）無「格局（幾房幾廳幾衛）」欄位。
- 实情：不是網頁沒有——591 列表 API 回應有部分格局、詳情頁有完整格局＋衛浴＋樓層＋電梯；
  是抓取層 conv_row 白名單式只留約 16 欄，其餘收到即丟、無法回溯。
- 同類丟失（12-31 查獲）：手機租盤列 town／floor／price 皆空；租盤類別（整層/套房/分租）未掃；
  所有 raw 回應體從未落盤。

## 改善方案（三層雙存契約）
A. 抓取契約：每次抓取＝雙存
   - raw 層：原始回應體（JSON/HTML）gzip → /mnt/d/h-data/raw/{source}/{date}/{sha16}.gz
     ＋ metadata 表 raw_index(url, ts, trace_id, sha, size, bucket)
   - 結構化層：payload 全欄直通（來源 row 原樣進 src_fields），canonical 選定欄只作跨源比對
B. 儲存契約（L1/datacore）：records 增欄 raw_ref + src_fields（additive，不刪舊）
C. 查詢層：json_extract(src_fields,…) 可查全欄；每池出「可用欄位清單」檢視
D. 退追順序：
   1. 手機 591relay conv_row 全 row 直通（v29）
   2. 本機 receive_phone_drop 雙寫
   3. datacore records schema 遷移（舊列標 legacy_lossy，raw 不可回溯）
   4. core 爬蟲（tnnrent/tnnsale/tnnsinyi/land）全 response 進 raw_index
   5. 詳情頁抓到即 raw HTML 雙存＋全欄位抽取
   6. 回溯補齊：已丟欄位自源重抓（併入 1231A 的 179 售＋租盤補齊行動）

## 1231A 收尾缺口（12-31 20:35 記帳）
- 售盤待補 35 件（今日額度）：清單 need_details_sale.json，明日本機補抓（含 raw 雙存）。
- 本輪前段 12 件僅選定欄、無 raw 文字層 → 併入 1231B 補抓。
- 租套房詳情 317 件 → 手機 v29 detail 模式今起跑（cap350、deadline 2350、斷點續），明晨收件解析。
