# Hermes Agent 對外部覆核（external-20261218）之逐條答覆

日期：2026-12-18｜覆核原件零字節更動（ZIP SHA-256 `96577c6e…0a23e5`）。
格式依覆核 §5 末段要求：逐條 accept/reject＋commit∕測令∕schema∕遷移∕離線整合跑。

## L0 hermes-egressd

| 項 | 判定 | 證據 |
|---|---|---|
| L0-1 嚴格網域保證 | **accept** | 三道閘（客戶端嚴格比對＋daemon 自報縱深＋空冊例外保留）＝`a739a6a`＋tag `p6-l01-strict-domain`；全量 `279 passed`；專家 L0 證物重跑 **UNEXPECTED SUCCESS**（原 FAIL 探針轉綠）；常駐重啟後煙測 `SMOKE_L01_OK`，health `interface_version l0.2` |
| L0-2 sidecar 發布閘 | **accept** | 閘＝`tools/check_browser_evidence.py`（collect∕junit 雙閘，靜默 skip＝紅）＋釘版 `playwright==1.66.0`（chromium-1259）∕`websockets==17.4`＋CI `browser` job（py3.13）＝`4848229`；正反皆驗（`EVIDENCE_OK`∕反例 exit=1）。**CI 放行為尚未完成**：runner 環境四脆斷言根因已取證修復（`a6706ee`，本地 8 passed 連 3 輪＋全量 279 綠），推送待用戶在場，其後以 CI 終態為準 |
| L0-3 威脅模型文件化 | **accept** | `b356996`（SPEC ∕DEPLOY 明文三道閘與空冊例外之威脅模型） |
| runner 取證紀錄 | — | run `50275540298`→`50277498230`→`50279542493` 逐輪縮小：①`ANOMALY untagged_connect`＋407（瀏覽器認證探測，代理正確拒）②favicon 404→`errors`（SPEC 口徑）③結算落後取樣→`settle_state`（15s 上限，逾時不平衡＝真洩漏照紅）④不釘全域精確計數，改釘不變式 `acquired==n_http==completed>=目標`＋`ledger=={}`＋HITS 逐路徑恰一次。E4/E6/E7 isolation 精確計數 runner 已連兩輪綠→不動 |

## L1 hermes-datacore

| 項 | 判定 | 證據 |
|---|---|---|
| D1–D6, D9–D10 | **accept** | v2 重寫 `core.py`（880 行）＝`db5f5e3`＋tag `p6-l1-fixes`：原子 outbox∕租約 token∕fencing∕失敗清理∕遷移交易＋受理閘門（SPEC §0-8：只准單條 `CREATE…`∕`ALTER TABLE…ADD`）∕可恢復註冊∕共用人參驗證∕`synchronous=FULL`；`47 passed` |
| D7–D8 | **accept** | absent/null diff 編碼∕冪等 `scan_round_id` 重試語意入 SPEC＋確定性回歸測（同上 commit） |
| 3 支殘留探針 | **書面收口**（前提失效型，非返工探針） | `docs/REVIEW-RESIDUAL-PROBES.md`（`e763f44`，未推）：`rev_one.py:83/165/206` 逐支論證原前提已被 v2 契約取代；SPEC §4 對照列已加。覆核方若不接受書面收口，請指明需哪種可執行反證 |
| 遷移∕回滾 | — | 受理閘門使破壞性遷移無法入冊；資料層鐵律無 delete API（`test_nodelete.py` 原文面 `_BANNED_SQL` 掃描）；回滾＝保留池只准更新（Ed 政策 11-04） |

## L2-L3 hermes-opscore（SPEC v0 → **v1**，`04740a9`）

| 項 | 判定 | 採納 |
|---|---|---|
| O1 | **accept** | 介面名對齊上游 REBUILD-PLAN §3.3/3.4（`task_register(name,cron,priority,bucket_tags[],entrypoint,config,…)`∕`task_pause/restore_note`∕`run_slot`∕`deliver→receipt`∕Message.v1）＋跨層錯誤映射 `schemas/error_map.json`（含 retryable∕retry_after_s）＋L0 熔斷→COOLDOWN 條文 |
| O2 | **accept** | 本層自有 `JournalStore`（`append_if_version(run_id,expected_version,transition,idempotency_key)`∕`load`∕`pending_outbox`；run 狀態＋冷卻預訂＋外發意圖同交易）＋`DeliveryAttempt` 狀態機；**UNKNOWN 絕不自動重發**（鐵律 8）；三崩潰點注入＋TG∕LINE 部分投放測例入 §7 矩陣。不託 L1 events 之理由成文（§4） |
| O3 | **accept** | 單一 `to_env`∕`whitelist_env` 表徵（v0 `to` 廢除）；`schemas/routing.schema.json` 上形＋`routing.example.yaml` 對齊——**正向 OK／反向（真 ID 形態、缺 to_env）皆拒絕已實測**；env 未解析→`route_env_missing` fail-closed；`route()==[]` 僅限 `mute:true`，其餘為錯誤 |
| O4 | **accept** | 通知失敗不死鎖（鐵律 9）；journal compaction 重放等價不變式＋checkpoint 崩潰測例；型別化 RoutingConfig＋唯一 transport 出口＝主防線，`-100\d{10}` 掃碼降為防衛縱深並誠實標明启发式限制 |

遷移∕回滾：SPEC v1 尚未實作，無資料遷移；v0→v1 欄位變動（`media_paths`→`attachments`）由 `Message.from_v0()` 適配、導入期後移除。

## L4-L6 hermes-realestate-core

| 項 | 判定 | 立場 |
|---|---|---|
| R1（骨架綠≠整合） | **accept 為發布閘** | 同意 CI 綠不作部署訊號。閘定義採納：pin L0/L1/L2/L3 不可變 commit∕tag→CI 裝 pinned 版→`tests/contracts/` 對 fakes＋一條 L0 fake→L1→L3 fake receipt 離線整合路徑＋嚴格版本∕API 相容檢查。**排程**：L1∕L2∕L3 穩定後（現 L1 候選 `db5f5e3`；L2/L3 待 SPEC v1 批准實作）方可填 platform_lock |
| R2（切軌歸屬∕世代令牌） | **accept 為切軌閘** | 採納切軌協議入 SPEC-L6：停舊任務→舊世代排空→冻结本地快照跑新碼→原子發布新世代→拒舊世代啟動→每邊界崩潰∕重啟測例；快照比對全離線、即時抓取仍經 L0。世代令牌與 L2 排程器共用（故 R2 測例在 L2 實作後展開） |

## 尚未完成∕誠實清單

1. `a6706ee`（egressd）∕`e763f44`（datacore）∕`04740a9`（opscore）**已 commit 未 push**——
   本機 unattended 政策禁推 main，需用戶在場之 session 執行；其後 L0-2 以 CI 終態定案。
2. R1 離線整合跑：依賴 L2/L3 存在，尚無法執行（非跳過）。
3. datacore 3 支探針採書面收口而非改探針（原件零字節更動），接受覆核方覆議。
