# TAUC 法拍每日掃描（Task 2 產出線）
查證基準日 2026-12-19：jobs.json 實值、task-registry-full.md（12-02 定稿）、各任務 RESUME∕SPEC 檔、記憶規則。

## 1. 目標
全台法拍公告逐日掃描入池（房屋∕土地分檔），供 3B∕看門狗∕查詢使用。

## 2. 口徑∕參數（來源：registry＋tw-auction-property-scan）
- 每日全扫；房屋∕土地分檔；件號=法拍ID；門牌需≥19字全地址規則沿用
## 3. 資料源∕方法
法拍源（toestate∕司法院系）；曾走 scanloop 引擎（tick 每5分∕讓路機制）

## 4. 現行排程∕狀態（jobs.json）
scanner `auction-daily-scan`：0 19 * * * **paused**；default `scanloop-tick` 5m **paused**
## 5. 產出∕交付
法拍池（/mnt/d/h-data）＋變動摘要

## 6. 現況快照
全停；池存續
## 7. 對新系統的需求
- 抓取走 egressd；入池 datacore；scanloop 的「新請求讓路∕插隊」需求＝opscore 受理閘∕pause 語意（scheduled 擋、manual 放行）已覆蓋，需覆核對照表

## 8. 開放問題
1. scanloop 是否退役（其功能由 L2/L3 取代）？
