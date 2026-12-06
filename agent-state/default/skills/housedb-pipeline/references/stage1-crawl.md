# 第 1 階段種子 URL 格式（591／信義）

所有模板餵 `seed add '<template>' --pages N --note …`；`{page}` 由 crawl 遞增（page 從 1 起）。

## 591
- 出售列表（SPA 新格式）：`https://sale.591.com.tw/?shType=list&regionid=1&section={代碼}`；舊 `/list?region=…&page={page}` 已回「頁面不存在」（12-04 實測作廢，勿再用）。`regionid=1`＝台北市；中山＝3、松山＝4，全區映射查 `~/Task1127A/scripts` 內 SECT 對照表，勿憑記憶猜。
- SPA `page=` 分頁參數無效（永遠回第 1 頁內容）；要加大發現量用篩選條件另登記多條種子，例如總價帶 `&price=1500_3500`。
- 土地列表（正常銷售全量正典）：`https://land.591.com.tw/list?region=1&kind=11&type=2&page={page}`（SSR 頁，非 BFF firstRow）。土地詳情＝`land.591.com.tw/sale/{id}`、新出售詳情＝`sale.591.com.tw/detail/{kind}/{kid}-{id}`，parser 皆已收（12-04 修複合併）。

## 儲存口徑（完整性抽查照此查，勿猜表）
- 掛牌價格在 `listing_snapshot.price`（每 listing 依 fetched_at 取最新列）；`listing.attrs` JSON 只有坪數/格局/樓層等、**沒有 price/kind 鍵**；`listing_attr` 是頁面原文標籤屬性（總價/單價/地址…），非解析欄位。拿 attrs 或 listing_attr 查價而宣告缺價＝誤判。
- 物件類型看 `listing.kind`（住宅/土地/辦公）。

## 信義房屋
- 列表頁：`https://www.sinyi.com.tw/buy/list/{城市slug}/{zip3}-zip`，台北市城市 slug＝`Taipei-city`。
  - 台北 zip3↔行政區：103 大同、104 中山、105 松山、106 大安、110 信義、111 士林／北投、114 內湖、115 南港、116 文山（zip 與行政區非完全一对一，抽查時留意）。
- 官方 sitemap（合法列表發現源，免猜 slug）：`https://www.sinyi.com.tw/buy_area.xml`，內含 `/buy/area/map/{城市slug}/{zip3}-zip` 節點；解析抓 `<a code=…>` 連結。
- 分頁格式未固化：先以單頁（`--pages 1`）入庫，需要多頁時先實測該列表頁分頁 URL 再登記。

## robots 實測基準（引用前重測）
- 591 www/sale/land：僅封 YandexBot，其餘放行。
- 信義：`Allow: /`，僅 Disallow `/sidredirect`、`/businesscard`（個資頁，本來就禁抓）。

## 修好 parser 後回補（缺價/缺欄位重解析）
- 把 URL 放回佇列：`update crawl_queue set status='pending',attempts=0,next_attempt_at=NULL,last_error=NULL where url like ?` — SQL 必寫 NULL，寫 None 會報 no such column。
- crawl 重抓既有 listing 是**追加**新 listing_snapshot 列，不覆寫歷史；回補後查最新 snapshot 列驗證。
- 信義降價 UI（無「總價」標籤）：「建坪單價 X 萬/坪」列之後價區＝舊價萬＋降幅%＋現價萬，現價入 price、舊價入 extra.previous_price；有「總價」標籤時標籤優先（已測）。再缺價先照此規則查 raw_page gzip text 找 UI 變體再改 parser。