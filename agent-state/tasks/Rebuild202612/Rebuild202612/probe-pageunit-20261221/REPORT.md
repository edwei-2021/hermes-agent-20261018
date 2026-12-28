# Loopback Chromium 頁次探測報告（2026-12-21）

对象＝egressd main `f4d3ebf`（頁次 v1.1＋DELTA），真 Chromium＋真 daemon∕UDS∕proxy，全程 127.0.0.1，零真站流量。腳本＝本目錄 `probe.py`（可重跑）；原始產物＝`probe.audit.jsonl`∕本次 stdout。

## 判定：通過（啟用前有 F1∕F2 兩項待處置）

> **12-21 午後補記（F2 修正後 RUN #5 覆核）**：Ed 裁 F2＝(b)（每文件重設計數、頁次帳∕計費不变）。實作＝新 phase `page_reload`（daemon 校驗同 child＋清零＋audit `page_document_reload`，permit 以 child 結帳）→ egressd **PR #12**（頭 `4184003`）。**RUN #5**：S2 同址重載全過、`page_document_reload 1`、`page_hard_cap 0`、`acquire_deny 0`、`acquired==completed 20`、`page_degraded false`（修正前同情境重載数次即永久 deny）。RUN #4 另揪出探測器「先 `terminate()` 再讀 state」順序錯（舊 RUN #3 靠时序侥幸），`probe.py` 正典版已修。F1＝**PR #11**（`launch()` 透傳 `page_unit`，預設 False，CI 全綠）。兩 PR 合併等 Ed 令。

| # | 情境 | 實測（分類器逐請求決策＋daemon 帳務） | 裁決 |
|---|---|---|---|
| 1 | 主文件＋img∕js∕延遲 1.2s 子資源 | `page_open` ×1（＝1 桶代幣）；4 子請求全 `page_subresource`（代幣 0、daily 各＋1） | ✅ 計價核心正確 |
| 2 | 同址重訪（同標籤頁再導航同 URL） | 主文件請求判 `page_subresource`（頁次 0）；3 請求照樣計 daily | ✅ 合 Ed 原則「主地址沒改變都算一個頁次」 |
| 3 | redirect r1→r2→final | 首跳 `page_open` ×1，後續跳經 network_lineage 併入同頁（各跳仍計 daily） | ✅ 跳數不重複計頁 |
| 4 | 主文件 429 | `page_open` ×1、代幣照扣不退款 | ✅ |
| 5 | popup（window.open） | popup 父∕子各為獨立 page epoch（各 1 代幣、pages_open=2） | ✅ |
| 6 | 關閉全部頁 | `page_close` 與 `page_open` 等數、pages_open→0、acquired==completed 無租約洩漏 | ✅ |
| 7 | 心跳 | journal `page_heartbeat`×10、無 lease 過期中斷 | ✅ |

診斷鏈（page_unit 下）：`diagnostic_status` 全零∕`page_degraded=false`。子資源誠實計 daily＝無免費通道。

## 發現

- **F1（啟用阻斷、一行修法）**：`ManagedBrowser.launch()` 不透傳 `page_unit`，生產路徑（L4 經 launch）無法開頁次制——本次探測是 launch 後手動 `mb.page_unit=True` 繞過。需一個一行透傳 PR（含 L4 側引數），啟用∕灰度前必須先併。
- **F2（語意問題、要 Ed 裁）**：`page_hard_cap` 是**頁所有權期間的累計請求上限**——情境 2 的同址重訪續用同頁，跨重載累積到 cap 即永久 deny（實測第 9∕10 請求 `page_hard_cap` 拒無期限，直到關閉頁）。對「重載＝同頁次」的計價，這等於同分頁重新整理次數被硬性封頂。選項：(a) 維持現語意∕灰度把 cap 調大；(b) 改成每文件生命週期或 in-flight 上限（需改碼＋測試）。
- 觀察（非缺陷）：`favicon.ico` 也算子請求（誠實）；state 的 `tokens` 差值受補充速率干擾，計費驗證須以 `page_open` 事件數為準；daemon 重啟讀同目録日誌會回放 daily（殭屍產物未清會污染讀數——探測教訓，非產品 bug）。

## 啟用鏈（F1∕F2 處置後才走到這）
G2′ 灰度 bsinyi：drain 現行頁→policy 改 `unit: page`＋四個顯式上限＋sidecar `page_unit=True`→重啟→對照 A6 基準（上游 3 請求∕deny 59∕violation 0∕selector_hits 18）。
