# 任務四：以特定目標地點為中心的捷運可達房屋掃描

條件：591 待售房屋（非土地）；捷運站步行可達；捷運＋步行 ≤30 分鐘到目標。

## 管線（腳本在 ~/.hermes/cache/scratch/mrt/，2026-10-31 西康里試跑）
1. `tpe_scan2.py` — 591 全量掃描（八區 section 輪詢，增量 state json；細則見主 skill）
2. `tpe_geo2.py` — 地址級地理編碼。Photon **不可帶 lang 參數**（lang=zh-TW 會全部失敗）；繁中地址直接查、同區守門、路名 fallback、QCACHE 全域快取。Photon 對長路段质心會偏 1km+，只可用於粗篩。
3. `tpe_filter2.py` — 粗篩：住→站直線×1.3≤1400m，t=步行+站→目標（站→目標用 haversine 步行估，偏保守）
4. Google 實查（browser session gmaps）：
   - 步行：`/maps/dir/{origin}/{dest}/data=!4m2!4m1!3e2`，主面板內文正則取「X 分」
   - 捷運：`...!3e3`；凌晨開工只顯示末班/首班選項（偏嚴守保守可接受）；選項行解析要**逐行 split**＋剝 U+200E/200F（正則直接匹配會因不可見字元全掛），mode 含 Line/捷運 才算捷運
   - 誤解析守門：min < 距離m/95 → 錯抓，用 dist/80 重算；用起點 input value 核對解析地點
5. `tpe_report.py verified.json 日期` → ~/HousePurchase/捷運可達房屋-{市}{目標}-{日期}.md

## 教訓
- 591 同一物件多仲介掛牌 → 驗證按地址（dist|addr），報告去重用 sig=(dist,addr,shape,ping,price,age) 只留一筆（西康里案例 362→175）
- **591 詳細頁網址正規格式 `https://sale.591.com.tw/home/house/detail/2/<houseid>.html`**（2=中古屋）；列表 DOM 抽到的 href `/detail/<id>.html` 是 404 死鏈，一律用 houseid 重建，報告內絕不直接輸出抽到的 url 欄位
- Markdown 表給 Ed 看要 ≤9 欄（太寬他的 viewer 只畫出第一列）：地址/型態/坪數/總價/單價/屋齡/通勤/連結
- 西康里案例 50 地址/175 物件合格；北岸大直側步行 6-24 分最多，港墘/大湖山莊側要文湖線轉乘 27-30 分邊界
- 站→目標純步行估時對遠站低估捷運加速、高估步行時間，兩誤差方向相反，粗篩偏保守安全
