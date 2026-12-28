# 01 housedb 掛牌資料庫（Task3  successor／12-06 起獨立 repo）
## 目標
建立全台掛牌長期資料庫：雙源（591＋信義）持續抓取→去重入库→供各任務查詢與覆核；是重建後 L1/L4 的核心資料資產。

## 現況快照（12-14）
- repo：`edwei-2021/hermes-housedb`（private，PR 制）＋本機 `~/HouseDB/proto`
- DB：`/mnt/d/h-data/housedb/houses.db`；listing 16,742、blocks（連續封鎖）5、佇列 pend≈11,164
- 種子池：5A∪1127A 聯集 52 顆（九區、全價帶、售/套房/車位，PR#15 由來見 skill housedb-pipeline）
- 回填：每日「半批制」（一天只吃一半種子，半批收工標記 BACKFILL_UNION_DONE；隔日 cooldown-resume 續跑）；平行 x2 worker
- 12-13 15:22 半批收工、12-14 09:14 自行 resume、4 支爬蟲在跑

## 口徑與關鍵規則（必須保留）
- 掛牌代碼＝永久識別號（591 完整代碼如 20993725；禁流水號）；信義 SY- 前綴
- 坪數正典＝591 詳情頁 hid_area（權狀坪）；列表頁使用坪禁用
- 去重法（1122A v2 沉澱）：座標先行（信義頁內嵌經緯度為錨，OSM 交叉核對；≤80m 強）＋門牌全配＋建坪±10%＋樓層必同＋格局（信義 rooms vs 591 ware；HTML 無格局）＋封面照 dHash 漢明≤6
- overpass-api.de 已被 591/OSM 相關永久封禁，勿用；改 Nominatim 交叉核對

## 方法與已知坑（必須帶進新系統）
- 出口：playwright chromium（fetch.py launch 未帶 proxy）；591 五天五連封鎖（12/10–12）教訓＝跨鏈無協調點時必然超額
- 解釋器飄移（12-12 教訓）：HB_PY 偵測釘死「有 playwright 那套 venv」；實測本機四套 venv、僅兩套有 playwright（1.66.0/165.2）
- DB 在 D 碟（9p）：爬蟲重寫時唯讀查詢會被鎖數十秒 → 查詢必帶 busy_timeout；URI mode=ro 不可用
- sqlite3 CLI 不在 PATH（PATH 飄移），一律 python sqlite3 模組
- 殭屍 crawl_run 列（138–141 running 零頁）＝下次跑自動收 abort 的設計要保留（崩潰路徑要收尾）
- 池只准更新禁刪；pool_registry.json 新鮮度閘

## 排程與程序（全停對象）
- housedb-daily-crawl 15:00／cooldown-resume 08:00／digest 08:30（TG 購買群 -1004465846558）
- 常駐：backfill worker×2＋resume 監看程。收尾方式：**等目前種子收尾再停**，不 mid-page 硬砍
- 429/封鎖處理：冷卻階梯＋consecutive_blocks 計數＋最長 24h 自動冷卻（新系統由 L0 出口層收編，舊腳本不另插中間層）

## 對新系統的要求
1. 591/信義抓取鏈必須「生在」出口閘門（L0）之上：全系統唯一被認可的抓取客戶端
2. 全域同站併發閘（根因修復）＋ Retry-After 服從（≤30 分鐘直接信）
3. DB schema 可重新設計（重建優勢），但 listing 資料與變更歷史原樣遷移（L1）
4. 冪等回寫＋崩潰收尾＋resume 從斷點續（禁重複抓同一頁）
5. digest 輸出格式（永久代碼、純文字）照 12 號檔

## 未決問題
- 回填進度凍結點（停在幾號種子）要在收尾時記錄
- 每日請求預算的正式數字（等專家對 L0 的 U4 拍板）
