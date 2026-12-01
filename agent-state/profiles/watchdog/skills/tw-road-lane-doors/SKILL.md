---
name: tw-road-lane-doors
description: Use when 共同任務1117A：某路段有哪些巷子＋每條巷每個門牌座標（台北市）.
version: 1.0.0
author: H
license: MIT
metadata:
  hermes:
    tags: [taipei, geocoding, doorplate, 1117A]
    related_skills: [tw-auction-property-scan, maps]
---

# 共同任務1117A：路段 → 巷子清單 → 全門牌座標（台北市）

## When to Use
使用者問「某路段有哪些巷子／每條巷的門牌座標」（台北市政府管區內路段）。

## 正典流程
1. 池：`/mnt/d/h-data/geo/tpe_door_202611.csv`（data.taipei「台北市門牌位置數值資料」民政局實測，115.8萬筆，每月更新；先查 pool_registry 新鮮度，跨月須重抓：dataset id b7c8e724-1e98-45ee-a0bd-f3840623ed97，資源 rid 由 dataset 頁 HTML `grep -o 'rid=[a-f0-9-]*'` 取得，`resource.download?rid=` 下載）。
2. 執行：`~/共同任務1117A/road_lanes.py <路段名>`（不含「段」→全段涵蓋；含「段」→單一段）。必須用 toolchain python 3.14.7（pyproj 已裝；系統 python 無 pyproj，且拒絕級數備援——教訓 11-13）。
3. 輸出到 `~/共同任務1117A/`：`<路段>-門牌明細-日期.csv`（行政區/路段/巷/弄/號/WGS84/TWD97/村里鄰）＋ `<路段>-門牌地圖-日期.kml`（資料夾 區/段/巷）。

## 要點
- 資料含樓層重複列（91號二樓＝同座標）：腳本以 (區,路段,巷,弄,號) 去重 →「每個門牌」= 去重後號級。
- 座標 EPSG:3826（TWD97 TM2 121）→ pyproj → 4326。
- CSV 的鄉鎮市區代碼非內政部編碼，是本檔內部序；12 碼對照表已用路段反查全數驗證，寫死在 road_lanes.py 的 DIST（10松山/20信義/30大安/40中山/50中正/60大同/70萬華/80文山/90南港/100內湖/110士林/120北投）。
- 路名 NFKC 正規化（號欄有全形數字）；巷/弄欄為純數字字串。
- 驗證習慣：交付前抽 1-2 個知名門牌（如忠孝五段10號→興雅里）核對座標落點。
- data.taipei frontstage JSON API 會 404，別浪费时间；直接用網頁 grep rid。

## 已交付
- 忠孝東路五段 1,603 門牌（11-16，~/TaskDoor/）；信義路一至六段 3,267 門牌（11-17，~/共同任務1117A/）。