# 單一掛牌个案追蹤（個案追蹤 watch 模式）

把一個銷售標的（信義代碼／591 houseID）追蹤到成交為止：降價、售出、下架、跨平台同件、下架後實價登錄價。僅變更才回報。

## 架構
- cron `no_agent` + `script=` 指向 `~/.hermes/scripts/watch_<code>.py`（正典腳本放 scripts，勿放任務目錄），`deliver` 指到交付群。stdout 空＝靜默；有變更才 print 精簡中文訊息。排每日 09:20/21:20 兩班。
- 狀態 `~/TaskN/data/p<code>/state.json`：每標的記 price、gone（連續下架班數）、dup（上次同件清單）、lvr_found/lvr_miss、lvr_stop。首次跑＝建基準不報。改腳本口徑前先刪除或升級 state，避免舊值誤報。
- **無變化報備（heartbeat，Ed 同意的預設）**：『僅變更才報』的看門狗須同時防『沉沒＝用戶懷疑有沒有在跑』——在售件自上次變動起 idle≥14 天且距上次報備≥14 天，發一則『已掛牌 N 天無變動，現況 X 萬』，之後每 14 天再報；任何變動重設計時器（state 記 last_change/last_beat，變動日寫 last_change 並清 last_beat）。新增追蹤案以開案日為錨；測試用 env 旗標跳過昂貴全列表掃描、勿改正式排程口徑。
- README.md 存案目錄：標的規格、基準價、機制、已判定非同一件的對照（避免下次誤判）。

## 信義狀態檢查
- 詳情頁 `sinyi.com.tw/buy/house/{代碼}`：HTTP 404 或 `__NEXT_DATA__.props.pageProps` 空＝下架（GONE）。狀態欄可能滯後顯示「仍有銷售可能」，以 `saleStatus`＋實際 `priceInfo.totalPrice.value` 為準。
- 價格以 totalPrice.value（萬）比對基準，任何增減都報。

## 591 同件比對（關鍵字搜尋不可用，改全列表比對）
- 關鍵字路由 `sale.591.com.tw/search/list?...keyword=`＝404；BFF `keys=` 引數被忽略；列表 `address` 只到路/巷、無門牌。正解＝拉完整个行政區待售列表再本地比對。
- 列表 BFF：`https://bff-house.591.com.tw/v1/web/sale/list?type=2&category=1&regionid={市}&section={區}&firstRow={0,30,...}&shType=list&sort=1`（UA＋Referer: sale.591.com.tw，sleep 0.25）。`data.house_list` 每頁 30 筆直到空頁；列表會重複 id，先以 houseid 去重。
- 詳情 BFF：`https://bff-house.591.com.tw/v1/web/sale/detail?id={id}` → `ware`：`price`（萬）、`area`（坪）、`floor`/`allfloor`、`street_name`/`lane`/`addr_number`、`hide_addr_detail`。不是 building_area/current_floor 那套欄名；無座標（要 pin 得抓 SSR html）。
- 同件判定（任一成立才報「疑似同件」）：同路段＋門牌號相同；或同路段＋建坪±0.6 坪＋同樓層。同巷不同樓層＝不同戶，寫進 README 備註不重復追。
- 照片比對：跨平台轉貼照片皆經重壓縮，位元組/pHash 比對不可靠；疑似同件附兩端連結交用戶肉眼核對，別聲稱自動照片比對。
- 成本：整區列表約 4,300 件 ≈ 143 頁；每班含詳情約 5 分鐘，勿塞進密集排程。

## 下架後追實價登錄
- 連 2 班 GONE 才判定下架（防單班 404 誤判），之後每班上 MOI 季檔 zip（見 references/moi-real-price-open-data.md）掃該路段門牌級記錄；命中即報登錄價並標「最後掛牌 X 萬」；未命中每班靜默續追，超過 ~12 班報一次「仍在等登記」。登記延遲約 1 個月。
- 「拍定/承受/標售」類訊息出現＝法拍程序介入，先問用戶是否停追，不自行收案。

## 腳本重寫安全
- 用 execute_code 重組既有腳本時，hermes_tools 的 read_file 回傳內容每行帶 `NNN|` 行號前綴——直接 write_file 回寫會把整個腳本寫壞。要整檔重建須先 `re.sub(r'^\d+\|','',line)` 剝前綴並立即 py_compile 驗證；日常改腳本一律優先用 patch 而不是讀了再整檔寫回。
