# THDB housedb 掛牌資料庫
查證基準日 2026-12-19：jobs.json 實值、task-registry-full.md（12-02 定稿）、各任務 RESUME∕SPEC 檔、記憶規則。

## 1. 目標
全都會區掛牌資料庫（591＋信義）：每日爬蟲∕每日摘要∕1127A 資料層∕回填種子。

## 2. 口徑∕參數（來源：housedb-pipeline skill＋registry）
- repo edwei-2021/hermes-housedb（public）；本機 ~/HouseDB/proto；DB /mnt/d/h-data/housedb/houses.db
- 爬蟲 591 15:00＋信義 02:30 池；digest 08:30→TG 購買群
- 5A∪1127A 聯集種子 52（九區全價帶售∕套房∕車位，PR#15）回填中（被全停中斷）
- 坑：回填腳本 HB_PY 釘死；DB 在 D 碟→查詢必帶 busy_timeout
- 退避政策：爬蟲退避∕冷卻參數化（cooldown-resume cron 08:00 曾設）

## 3. 資料源∕方法
591 requests＋信義 playwright（防呆：渲染失敗=0 會誤判全下架，需「抓取失敗≠下架」狀態區分）

## 4. 現行排程∕狀態（jobs.json）
default `housedb-daily-crawl` 0 15 **paused**；`housedb-daily-digest` 30 8 **paused**；`housedb-cooldown-resume` **paused**；`housedb-txn-daily` 0 15 **paused**
## 5. 產出∕交付
digest→TG 購買群；查詢介面（sqlite）
## 6. 現況快照
全停；52 種子回填未完，resume 點在 PR#15 流程
## 7. 對新系統的需求
- 爬蟲抓取走 egressd（429∕封鎖退避由 L0 中樞）；資料入 datacore 池，houses.db 轉為視角∕物化
- 「抓取失敗≠物件下架」狀態語意寫進契約（datacore revisions 需區分 缺失原因）
- 回填∕補掃∕退避全部狀態機化（崩潰可收尾）

## 8. 開放問題
1. housedb 與 L4 池分工：houses.db 保留為唯一查詢層，或 datacore 池直接供查？
