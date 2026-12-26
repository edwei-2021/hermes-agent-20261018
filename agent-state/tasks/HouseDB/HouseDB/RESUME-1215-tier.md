# RESUME：tier 分層上線（續跑起點 12-15）

## 已完成（12-14 深夜）
- PR #25 已合併 main=3af86b2（更新分層 tier，194 測全綠）
- 實庫 `watch sync-reports`：報告代碼 3,210／命中 1,676 → **tier1 = 1,676**、tier2 = 1,801
- tier0：property **1342**（1114D 春暉新世界群，21123431 為重複記錄指向它）已用 SQL 標 tier0

## 未完（明天接這跑）
1. ✅ **根因已定案（12-15 凌晨）**：不是 save bug——信義單頁 playwright 抓取要 2–4 分鐘，外層 timeout 150/170s 攔腰殺在「快照已入庫、match 掛 property 前」→ 半截態（listing 有、property NULL）。快照實證：raw_page 17045–17048（5152MB×3、1906UZ，全 200 完整 17KB）。
   - **教訓**：housedb fetch 信義單頁外層逾時要 ≥300s，或走佇列。已寫進 RESUME，待入 skill。
   - 修法執行中：re-ingest 既有快照（完成）＋全庫 match.run（**>10 分鐘，背景 proc_24ec596d0635 跑，tmp_finish_1214.py**）。跑完 → `watch add --source sinyi --source-id 5152MB/1906UZ --tier 0` → `watch stats` 驗 tier0≥3
   - 21099548 同為半截態，match 跑完應一併掛上（它與 1342 同群，dedupe 會自動併）
   - ⚠ match.run 全庫要 >10 分鐘——白天 15:00 流程若天天全庫 match，時間要算進爬蟲預算；觀察
2. ~~修好後：fetch 信義兩支~~ → 不用重抓，見 1
3. `watch stats` 驗證 tier0 ≥3（1342＋信義兩支）
4. 15:00 爬蟲跑完後驗新策略：期待覆核排入 ≈120–180 頁/日（tier1 1,676÷14）、`crawl_state` consecutive_blocks 不再爬升到 5、無長冷卻
5. 對 Ed 報告擋鎖率對比（12-13 前 vs 分層後）

## 待辦（非阻塞）
- `watch add` 對重複記錄（duplicated 指向 primary）無法標 → 之後 PR 加 `--property` 直接標
- 1122A 轉入 housedb 後，其自有 watchdog（watch_1122a.py）與 tier0 日更是否重複，觀察一週後決定收併

## 快速指令
```bash
cd ~/HouseDB/proto/skills/real-estate/listing-db-pipeline/scripts
D="--db /mnt/d/h-data/housedb/houses.db --data-dir /mnt/d/h-data/housedb"
python3 -m housedb $D watch stats
python3 -m housedb $D watch add --source sinyi --source-id 5152MB --tier 0
```
