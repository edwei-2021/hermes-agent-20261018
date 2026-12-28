# 12-23 晨間復機 checklist（591 被標事件後續）

背景：12-22 16:16 591 把本機 IP 標記（單日 495 筆）。Ed 定案：單 IP 安全線 250/日、
≥200 頁列表門檻＝單 IP 合計、房地產僅走新軌。今晚已完成（待合併部署）：
- egressd PR：403 獨立窗熔斷（forbidden_window_s=600/forbidden_trip_count=3）
  ＋ b591 daily 250、rate 3/分（分支 fb403-breaker-1222）
- core PR（egressd 合併後才開，PR 不累積）：SALE_FUSE 150／RENT_FUSE 80

## 步驟（依序）
1. 確認 egressd PR 已合併 → 本機 `git pull` → daemon 政策熱重載（reload_if_changed）；
   驗證：`~/.hermes/scripts/egressd_state_probe.py state`＋政策 sha 更新、
   `b591` 桶 daily=250 rate=3 生效。
2. 若 b591 桶目前是熔斷態（protected 無倒數）→ 管理 RPC `breaker_reset` 後才准探測。
3. **單頁探測測標**（只發 1 筆，走 egressd client 正常領證歸證）：
   bff-house sale/list 第 1 頁 → 200＝解標；403＝仍在標記期，維持全停，
   2 小時後再測一次（≤3 次/日，別連發）。
4. 解標後：`cronjob_manage resume` 0eff492faeb3（newtrack-daily-collect 15:00）
   ＋ 4eab690c55e8（gray-sinyi-daily 15:00）。信義腿今日實測 785×200 無事，不動。
5. 當日照護：15:00 跑完查帳本 `egressd_audit.jsonl`：
   - b591 complete 總筆數 ≤250（列表 ≥200）
   - 403 計數＝0（若 >0 且熔斷觸發＝新機制生效，回報 Ed，24h 冷卻內別手癢重試）
   - 429 throttle 記數
6. 回報 Ed：一則（跑了沒、幾頁、有無熔斷）。

## 禁事
- 禁手動探測/重試疊量（今天 282 筆手動測試是元凶之一，15:00 前不要碰 591）
- 禁在跑批中途插測其他 591 端點
- b591 protected＝熔斷後無自動半開，一定要人工 reset；reset 前必先單頁測標

## 探測輪帳（12-23）
- r1 07:30 → 403 FLAGGED
- r2 10:26 → 403 FLAGGED
- r3 12:28 → 403 FLAGGED（末輪，實據：FetchError('http_403 for https://bff-house.591.com.tw/v1/web/sale/list')）
- 處置：全停維持、0eff492faeb3＋4eab690c55e8 維持 paused（12:28 覆核過）、不再排重試，等 Ed 裁。

## 後續規劃（不急，等 Ed 排）
- 深頁層輪替（全量 900+450 頁 > 250 日額 → 多日輪替方案）
- 第二出口（第二 IP）評估結論已給 Ed，未准未動
