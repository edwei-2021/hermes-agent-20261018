# 任務3C — 591 正常銷售土地 × 任務3A 條件（2026-11-04 定案）

管線目錄：`~/Task3/scripts/c3/`（pre3c→fetch3c→near3c→report3c），掃描器 `~/Task3/scripts/land_scan_1104.py`，報告產生器（任務3土地檔）`~/Task3/scripts/land_report_1104.py`。

## 掃描口徑（不同於房屋的 BFF firstRow！）
- 土地列表正典＝SSR HTML：`https://land.591.com.tw/list?region={rid}&kind=11&type=2&page={N}`（台南=15、高雄=17）；`page=` 有效、無 firstRow 機制。
- 需 cookie jar＋`-L`；直抓可能只回 116 bytes。
- 終頁判斷用第 1 頁 pagination max page 探測，勿用「連續重複筆數」启发式（會誤停）。

## 3C 規格（Ed 11-04 確認）
- 池：全市土地全量 → ≤1500萬、排除持分/共有；坪數正典＝詳情頁「土地面積」，開價單價＝開價÷登記坪數。
- 兩類分開：建地類(J/BJ)／農林漁牧其他(N/BN)。
- A 獲利空間＝開價單價÷同段同使用類別近3年實價中位，最低前 30；<3 件不列比率。
- B 台積電近距＝fab_bounds 廠中心 3km 圓內全部，標距離＋廠名。
- 每市兩檔純文字：`~/HousePurchase/任務3C-市-{獲利空間|台積電近距}-日期.txt`；禁表格/markdown；實價附案號＋Google 直連。
- 驗收：一覽行數＝細節區塊數（report3c CHECK 行）。

## 踩過的坑（必查）
1. 類別詞彙兩側必須同字彙表：實價池用「農林/建地」、標的用 O/B —— near3c 要有 SIDE_MAP，否則分母 96% 被誤濾且毫無錯誤訊息。判後命中率应 >85%。
2. 非都使用編定「甲/乙/丙/丁種建築用地」要歸建地類（關鍵字含『建築』）；都市分區欄是單字『住/農/商/工』——關鍵字需含單字『工』。
3. 河川/排水/交通/國土保安用地→歸其他(O)，勿因 pre 誤標 B 進建地類。
4. district centroid 用 Nominatim 必須節流 ≥1.2s＋Photon 備援；被限流時回空 JSON 不是錯誤，會把整市候選圈清成空（candD {} 就是徵兆）。失敗的 None 要從 cent3c.json 清除才會重試。
5. A 組預選 80/市只用「區×類中位」粗排（fetch 預算控制），正選比率仍用同段分母。
