# ⚠️ 本目錄非最終結果 — Work In Progress

- 任務1212（新竹市北區光田里水田街206巷47號 1km：銷售公寓／3年實登公寓／出租套房）
- **2026-12-12 經 Ed 決定取消**，三項清單未跑完、未交付，一切產出皆半成品
- Ed 指示（2026-12-12）：**2027-01-01 之後可刪除此目錄**

## 內容物（均 WIP，勿引用為結論）
- `data/pool_sale_591.json`（591 新竹市销售池 7,747 件）、`sinyi_*.json`（信義新竹市 1,233 售／41 租）
  ↑ 池副本；正典池在 `~/HouseDB/proto/data/sinyi/` 與各任務掃描池，刪本目錄不影響
- `data/lvr_sale.json`、`lvr_rent.json`（實登新竹市 112S1–115S3 全量，正典原始檔在 `/mnt/d/h-data/lvr-cache/season/`）
- `data/hszcity_door.db`（新竹市門牌坐標庫 21 萬筆；**原始 CSV 在 `/mnt/d/h-data/geo/hszcity_door_*.csv`，不受本目錄刪除影響，其他新竹任務可沿用**）
- `data/rent_591.json`（591 套房暫存）、`scripts/`（未完成腳本，含 hgeo.py 門牌級定位模組）

## 依賴檢查（2026-12-12）
其他任務（Task3/HouseDB/Task5/共同任務A/sysops scripts/cron）**無一引用本目錄** → 到期刪除安全。
本目錄亦無 cron 排程掛勾。

## 若日後重啟類似任務
- 中心點正典：水田街206巷47號 = (24.8104609, 120.9697921)（民政局門牌坐標；OSM 路名點偏北 580m 勿用）
- 公寓口徑（Ed 訂）：無電梯、總樓層 1–5、≥15 坪
