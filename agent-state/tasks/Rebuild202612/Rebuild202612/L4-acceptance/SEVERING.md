# 切割表：共同部分（下層）vs 任務要求（上層）
下層＝L0 egressd／L1 datacore／L2＋L3 opscore（已全部覆核收案，**驗收包不重測**）。
上層＝L4 業務層；每項都有對應驗收測試（紅＝未實作之契約）。

| 需求（R#） | 切割 | 下層證據（已結案） | 上層落點（驗收測試） |
| --- | ---| --- | --- |
| R1 出口限流∕退避∕bucket | **下層** | egressd 279 測∕health `l0.2` | —（僅 fake 注入） |
| R2 抓取失敗≠下架 | 下層機制＋上層語意 | L1 revisions 附加寫入∕存在性 diff（54 測） | test_t03_fetch_failure_is_not_absent∕test_thdb_digest_counts_only_verified |
| R3 雙源交叉 | **上層** | — | test_t03_dual_source_both_required |
| R4 池紀律∕新鮮度閘 | 下層機制＋上層閘 | L1 附加寫入不可變∕revisions | test_cross_cutting_pool_reuse_gate（沿用閘）；registry 條目 |
| R5 永久識別號主鍵 | 上層（契約用下層主鍵） | L1 pk 契約 | test_t05a_entries_use_permanent_591_ids∕test_tauc 主鍵冪等 |
| R6 舊池沿用閘∕禁預篩漏件 | **上層** | （教訓歸檔） | test_t03b_bbox_prefilter_never_drops∕test_cross_cutting_pool_reuse_gate |
| R7 座標三源定錨 | **上層** | （教訓歸檔） | test_t1127a_three_source_gate_blocks_bad_center |
| R8 口徑外置 | **上層** | — | test_cross_cutting_no_embedded_caliber_numbers∕各 caliber load 測 |
| R9 註冊表化∕死路徑零容忍 | 下層手法∕上層內容 | L2 cron reconciler 死路徑測法 | test_twatch_four_watchdogs_registered∕test_registry_rejects_dead_paths |
| R10 新請求優先∕讓路 | **下層** | opscore 受理閘（scheduled 擋∕manual 放行，67 測） | test_cross_cutting_scheduled_paused_manual_passes（僅驗接線） |
| R11 狀態機完整∕崩潰收尾 | 下層模式∕上層實例 | opscore∕datacore 狀態機測 | test_thdb_backfill_resumes_from_cursor∕test_crash_still_delivers_closure |
| R12 僅變更∕去重告警 | 下層事件去重∕上層狀態機 | opscore reporting 去重 | test_t1122a_only_change_alerts∕test_twatch_only_change_and_merge∕test_t1114d |
| R13 終態確認閘（先問 Ed） | **上層** | — | test_t1122a_terminal_needs_human_confirm∕test_twatch_terminal_asking∕test_t1114d_sold_needs_confirm∕下架≠賣出 |
| R14 投遞路由紅線 | 下層投遞∕上層路由表 | opscore delivery∕reporting 契約 | test_cross_cutting_system_alerts_route_home_only |
| R15 報告正規化∕禁流水號 | **上層** | — | test_t05a_entries_use_permanent_591_ids |
| R16 交付附證（SHA blob） | 流程約定 | — | 不在測試內（流程） |
| R17 誠實失敗∕partial | 下層原因碼∕上層語意 | Yielded 原因碼正典 | test_cross_cutting_partial_never_reported_as_done |
| R18 平行跑對帳閘 | **上層∕切勤流程** | — | 切勤時以對帳腳本執行（非 pytest） |
| R19 凍結不覆蓋 | 策略 | — | 不在測試內（repo 紀律） |

## 任務要求→測試對照
T03→test_t03_listing_scan（4）∕T03A→test_t03a_lowball（5）∕T03B→test_t03b_geonear（3）∕T03C→test_t03c_land（2）∕T05A→test_t05a_apartments（3）∕T1122A→test_t1122a_watch（3）∕T1127A→test_t1127a_radius（3）∕TAUC→test_tauc_daily（2）∕TWATCH→test_twatch_group（3）∕T1114D→test_t1114d_price_only（3）∕THDB→test_thdb_pipeline（3）∕跨任務→test_cross_cutting（6）。
