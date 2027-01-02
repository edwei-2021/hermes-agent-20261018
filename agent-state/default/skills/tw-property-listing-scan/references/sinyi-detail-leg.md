# 信義詳情腿（sinyi.com.tw）接法與坑

## 主鍵與 URL
- 列表正典主鍵＝`houseNo`（`objectId` 可能為 null，不可當主鍵）。
- 詳情 URL 一律組正式網域 `https://www.sinyi.com.tw/buy/house/{houseNo}`。列表自帶的 `shareURL` 是 `sinyi.in` 短域——不在 egressd 域名冊，請求會被 `no_bucket_map` 直接拒發（見 egress-rate-control/references/egressd-client-usage.md）。

## 座標／距離
- 信義列表 jsonl 自帶 `latitude/longitude` → 直接 haversine 套半徑鐵則，免 geocode。
- 列表**沒有** `pre_dist_m`/`dist_m` 欄：任何依賴預篩距離欄的過濾對信義全數判 0（靜默空池的根因之一）。新腿一律用座標實算。
- 詳情頁同列表頁有 `__NEXT_DATA__` 可結構化解析；抓取照抓取雙存鐵律（raw html gz ＋ 全欄 payload，payload 併入 list_fields 直通）。

## 桶與節拍（policy/buckets.yaml `bsinyi`）
- `unit: page`、`egresses: dynamic`（必須宣告實際出口 IP）、`rate_per_min: 7`＝Ed 核准試值，**勿自行拉高**（10/分實測出 ~26% 200 空殼＝指紋嫌疑訊號）；空殼率>10% 回落 5。
- 每 IP 額度 350/日 → 千件級抓取會觸發 4–5 次 daily_budget，外層循環遇 QUOTA_WAIT 短睡等看門狗自動重撥開新帳即可，勿中斷。
- 表頭三同：Chrome UA/Accept/Accept-Language/Sec-Fetch 全套＋Sec-Ch-Ua 對齊列表腿（裸 UA＝事故）。

## 外層循環骨架（sinyi_detail_loop.sh 模式）
每輪：以「列表 haversine ≤ 半徑 − 已完成 pk」算待抓數 → 0 則 ALL DONE 收工；非 0 跑一輪 fetch（timeout 包顶）→ log 見 daily_budget 則 sleep 等重撥。看門狗（雙腿版 wd）逐腿巡佇列＋死腿自動重啟本循環。
