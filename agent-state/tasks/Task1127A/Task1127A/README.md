# 定期任務 1127A（2026-11-27 開案，Ed）

每 3 日執行。中心＝台北市中山區合江街55巷31號（OSM 驗證座標 25.056948,121.540387），半徑 3 公里。

產出兩節：
1. 公寓 15 坪以上、正在銷售的標的（地址／坪數／總價／每坪／距離／連結）
2. 10 坪以下、正在出租的套房租金（＋實價登錄租賃對照）

來源（超出 591＋信義 之外至少三家其他來源）：
- 591（BFF list/detail，權狀坪正典 hid_area）
- 信義房屋（循環池 sinyi/台北市_sale/_rent.jsonl ＋ 詳情頁 detailData 座標）
- 永慶房屋（Googlebot UA SSR 列表，每區前 32 筆，公寓樣本可能為零——_coverage 僅參考_）
- PTT home-sale（近期 [賣/台北/各區] 文章，发文自報條件）
- 內政部實價登錄 LVR 租賃 12 季池（對照用，附案號）

執行鏈：
- cron 定期任務1127A-合江街3km掃描（job d93426b03c31）`0 14 */3 * *` no_agent
- script ~/.hermes/scripts/kick_1127a.sh → detached ~/Task1127A/scripts/pipeline1127a.sh
- pipeline1127a.sh：`fetch_591_sale → fetch_591_rent → fetch_sinyi → fetch_yungcing_sale → fetch_ptt_sale → fetch_lvr_rent → fill_rent_floor（591詳情補樓層）→ report1127a（txt＋TG摘要）→ kml1127a（兩檔KML）→ hermes send 摘要＋檔＋KML 到 TG 群 -1004465846558`
- KML（Ed 11-29）：kml1127a.py 出「銷售公寓」＋「套房出租」兩檔；每筆 name/description 含原有報告欄位＋每坪單價＋每坪單價排行（1＝每坪最低，跨來源同池排序）；圖釘 1-10 名用編號、其餘綠/黃/紅＝前/中/後段；座標 join pin_591／sy_sale_detail／rent_pins＋Task5 舊池種子（t5a4 pin_cache／sy_detail_v2、t5a4c rent3k_pins）＋geo 回退。
- 第二節套房（Ed 11-29 增修；當日晚標記改字樣）：591/信義掛牌含電梯大樓套房；建物形態取自 rent_pins shape；樓層缺漏由 fill_rent_floor.py 抓 591 詳情回填（data/rent_floor.jsonl，只補本輪 id）；公寓/透天厝且樓層≥5 者，標籤與氣泡加註「(>4)」（條件仍是 5 樓以上，僅標記字樣由 (>5) 改 (>4)，Ed 11-29）；LVR 實價租賃對照改用官方「出租型態」欄（僅獨立/分租套房，電梯大樓套房自然納入，雅房/整棟排除）
- 全部增量快取於 data/*.jsonl（池只准更新禁刪）；diff 基準 data/state.json（新增/下架/調價）
- lock 目錄 data/lock 防重疊
- **標的存檔（Ed 12-01：防下架失憶）**：report1127a.py 每期寫 data/report_items.json（本期列出全部標的之全欄位）→ archive_1127a.py（鏈尾，KML 之後）：
  1. data/arch_items.jsonl 歷史資料表（每期每鍵一列：掛牌全欄位＋591售 BFF 全 ware/desc/pin＋信義 detail join＋PDF檔名）
  2. 頁面 PDF 快照 /mnt/d/h-data/1127a-archive/pdf/<鍵>__<日期>.pdf（僅價格|坪數 sig 變動才渲染新檔；下架件保留最後一版；headless chromium 直出，591 桌面頁實測含完整內容）
  3. /mnt/d/h-data/1127a-archive/index.csv 最新一期總覽表（utf-8-sig，Excel 直開）
  591 租賃 BFF detail 端點已死（回錯誤JSON）→ 租賃欄位以列表池＋rent_pins shape＋rent_floor 回填為準，頁面資訊以 PDF 快照為準。
  完成後 COVERAGE 行（快照 x/y、明細 x/y）自動補發 TG 群；PDF 存放於 D 碟（>30MB 資料規則）。

坑：
- 車位口徑（Ed 12-01 新增）：報告第三節＝1km內銷售中車位（591＋信義雙源，依距離排序，欄位含車型/單價/距離）。591車位＝sale列表 BFF `kind=8`（列表無座標，SSR詳情頁 "latitude"/"longitude" 取座標，勿用BFF detail以免限流）；詳情頁URL與房屋同格式 /home/house/detail/2/<id>.html。信義車位＝Task3信義池 build_purpose=車位，須面積≤30且價≤2000萬前置濾除「含車位價住宅」混入。池3km（park_591_pool.jsonl 座標增量快取；park_sy_detail.jsonl 詳情快取），報告層濾1km；車位件一併進 diff/下架追蹤(watch kind=車)/存檔PDF/index.csv類別=車位。
- 出租車位口徑（Ed 12-02 新增）：報告第四節＝1km內出租車位，必分三類【坡平｜機械｜平面但入口機械】（t1127lib.park_class：坡道機械/坡機→機械；坡道平面/坡平→坡平；機械＋平面詞並現→平面但入口機械；倉儲→機械）。來源：591＝rent SSR `rent.591.com.tw/list?region=1&section=N&kind=8`（BFF rent 無車位；卡片缺價以詳情 `"price"` 補；詳情「車位類型」欄 ptype 併入分類文本；座標用詳情內嵌 pin 正則）＋信義＝Task3租賃池標題含車位/停車，詳情 houseno 頁 SSR JS 內嵌座標正則 `'12x.x'==''&&'25.x'` 與形態詞 ptxt。池3km park_591rent_pool.jsonl／park_syrent_detail.jsonl，報告濾1km。車租進 diff/下架追蹤(kind=車租)/存檔PDF/index.csv類別=車位出租；價格單位元/月（watch 格式條件：萬 限 '車' in key 且 '租' not in key）。
- 本機 WSL 原無中文字型 → headless PDF 中文全部空白（Ed 12-01 發現）。解法＝使用者層級安裝 Noto Sans TC（~/.local/share/fonts/，jsDelivr googlefonts/noto-cjk SubsetOTF/TC，免 sudo）；驗證方式＝pypdf 抽取應有正常 CJK 且無 \x00 洞。若 PDF 又出現中文空白，先 fc-list :lang=zh 檢查。
- 本機 WSL 系統 DNS 掛掉 → t1127lib.dohpatch()（requests 走 DoH JSON）；測試 DNS 死活必用真實公域名，localhost 走 /etc/hosts 會誤判正常。
- 列表坪數不可靠：銷售以詳情頁 hid_area 權狀坪收口；租金以詳情頁坪數。
- 距離一律物件實際座標（591 詳情 pin／信義 detailData／門牌庫／OSM），禁行政區中心近似。
- 永慶 SSR 只回各區前 32 筆且 filter 參數無效（typical_filter 等皆同一批）——不足由其他來源補。

## 591 BFF 坑紀律（11-28 定案）
- 列表 `bff-house.591.com.tw/v1/web/sale/list`：結果在 `data.house_list`（非 `records`）；面積欄＝`area`（純數字字串，**非** `info_ping`）；詳情 `v1/web/sale/detail?id=` 現行回 `status:0`＝有效（勿用 status==1 當閘門），資料在 `ware` 節點（`ware.area`＝權狀坪、`floor/allfloor/houseage`）、pin 在 `location.lat/lng`（字串需 float）。
- **詳情端點併發限制：8 threads 會回空 body（bot gate）；正解＝3 threads＋空回應退避重試 4 次**。列表端點 9 區×10 頁併發 OK。
- `parse_ping` 必同時認純數字（'82.52'）與帶「坪」字串。
- 591 詳情 SSR `buy.591.com.tw/<id>-house-all-sale.html` 對 requests 只回 ~380B JS gate，死路勿試。
- 本機 DNS 半死：`t1127lib.dohpatch()` 一律強制 DoH，所有 requests 前必 call。

## 明日開機待辦（11-28 夜暫停時狀態）
1. 補跑報告（優先）：`bash -c 'V=venv/bin/python3.14; $V fetch_591_sale.py && $V report1127a.py'`——det 快取已 325/2083（96% 有權狀坪），續抓即可；完成後自驗「?坪 0 筆」再交付 TG 群。cron 14:00 自動備援。
2. Ed 指令：1127A 額外來源（永慶/PTT/信義租/其他）**併入循環掃描任務**，但**限制區域範圍**（建議限定中心 3km 內 9 行政區，勿全域）。
3. 教訓已記：BFF detail 頂層即 ware/location（無 data 信封）；詳情併發 3 執行緒以內。

## 報告口徑定案（Ed 11-28）
- 報告一律 **1 公里**（銷售與套房出租都是）；銷售公寓限 **2/3/4 樓**（樓層未知排除）。
- 底層掃描池維持 3km 不動，範圍在報告層（report1127a.py RKM/FLOORS）過濾，改範圍不重抓。
- state.json 採 scope 標籤制，換口徑首期自動重設 diff 基線。
- 出租只列**套房**（獨立套房／分租套房），**雅房排除**；掛牌清單**依距離排序**（非租金）。Ed 11-28 定案，scope=1km_f2-4_suite_dist。
- 591 銷售連結正典（Ed 11-28 指正）：https://sale.591.com.tw/home/house/detail/2/<id>.html（禁 buy.591.com.tw/<id>-house-all-sale.html）。
- 下架偵測：BFF sale/detail 回 ware 空（address/area=None）＝掛牌已下架；fetch 快取 qztry=1 且 addr/qz 皆空即剔除，報告【與上期比較】單列。report1127a.py 已內建。
