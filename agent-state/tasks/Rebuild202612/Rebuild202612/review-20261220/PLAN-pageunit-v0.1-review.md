# 修改方案（v0.1 送審，未動工）：頁次計價落地到 L0
基底：hermes-egressd main `04ffbb0b7df8f1d0642691f04b4e66b7750e16d4`｜依據：SPEC-REQ-pageunit v1.0（凍結，O1–O4 定案）｜日期 2026-12-20

## 0. 一句話
准入帳單位由「request」改「頁次」（主地址不變＝1 頁次），硬頂帳照記真 request（兩帳同源）；子資源免逐筆准入、第三方除外。

## 1. 模組級改動清單（blob 皆在基底 SHA）
| # | 模組 | 改什麼 |
|---|---|---|
| M1 | [ledger.py](https://github.com/edwei-2021/hermes-egressd/blob/04ffbb0b7df8f1d0642691f04b4e66b7750e16d4/egressd_sidecar/ledger.py) | 頁次對象＋`page_key=(context_id, target_id, main_url含query)`（R1∕O1）；事件流每條補 `page_id`∕`host`；准入帳（頁次）∕硬頂帳（真 request）兩個聚合視圖由**同一事件流**推導（R4，不另立計數器） |
| M2 | [browser_gate.py](https://github.com/edwei-2021/hermes-egressd/blob/04ffbb0b7df8f1d0642691f04b4e66b7750e16d4/egressd_sidecar/browser_gate.py) | 主文件請求→申請頁次准入（打不出令牌→整頁拒絕，行為同現行）；`page_key` 在續∕子資源直放行只記硬頂帳；reload∕back＝新 `page_key`（O4）；**站外第三方域名維持逐筆准入**（O3）：以政策域名單判「受保護目標站」 |
| M3 | [governor.py](https://github.com/edwei-2021/hermes-egressd/blob/04ffbb0b7df8f1d0642691f04b4e66b7750e16d4/egressd_sidecar/governor.py) | `acquire()` 增可選欄位 `page_id`∕`is_subresource`（RPC 向後相容：舊客戶端欄位缺席＝現行逐筆行為） |
| M4 | policy/buckets.yaml | 桶宣告新增 `unit: page`（僅 bsinyi∕b591 先試）；無此欄位＝逐筆制原樣運行；daily cap 語義補註「真 request∕日」（O2，數值不動） |
| M5 | trace∕稽核 | audit 行補 `host`∕`page_id`∕`unit`（兩帳可對账的欄位基礎） |

## 2. 頁次狀態機（R3，崩潰路徑收尾完整）
`open(主文件准入) → inflight(子資源記硬頂) → settle(load事件|TTL|target關閉|崩潰)`
- 崩潰∕斷線：靠既有 lease 回收就地結算（與 grant/settle 同構，不新增狀態機語義）
- 頁次併發＝inflight 頁數（准入帳速率 5 頁∕min 依 R1 鍵去重）

## 3. 單頁失控防護（R5）
單頁真請求 > **300**（＝2× 實測自有域名單頁 ~150，見規格 §5 推導）→ 停發該頁後續子資源＋記 ANOMALY 事件；不影響其他頁次。

## 4. 測試清單（全要證據，skip＝未過）
- **G1 unit∕整合**（新檔 `tests/test_pageunit.py`∕`test_pageunit_browser.py`）：頁次准入∕主地址變更→新頁∕iframe 歸屬 top-level∕popup 新頁∕reload 新頁∕殺 daemon 崩潰結算∕**兩帳同源一致性**（同一事件流重放，准入帳頁數∕硬頂帳筆數可互推）
- **G2 CI 具名步驟 B7**（browser job）：`test_pageunit_browser.py` 全執行＋junit 閘 `--min-tests`＝宣告數（沿用 B6 模式）
- **G3 不回退**：HTTP 直連既有測試∕E1–E10 全綠零跳過
- **G2′ 真站手動（非 CI）**：A6 同指令重跑新列表頁→自有域名必要資源 fail＝0、卡數 ≥18、兩帳筆數對账（依**屆時已部署**政策核帳）

## 5. 遷移∕回滾
1. 先併 M1–M5（`unit: page` 未掛任何桶）＝**零行為變更**
2. 灰度：僅 `bsinyi` 掛 `unit: page` → 跑一輪真實掃描觀察兩帳
3. 穩定後 `b591` 跟進；回滾＝移除 yaml 該欄（單字元級操作，舊行為立即恢復）或 revert PR
5. daemon 重啟：頁次狀態隨 state-dir 快照∕租約回收處理，無新持久化需求

## 6. 交付序
L0 一張 PR（M1–M5＋G1∕B7）→ CI 全綠合併 → 真站 G2′ 手動核帳 → 回報各閘 SHA∕執行數∕skip∕fail∕error。L4∕diagnostics 不受影響；`--raw-out` 治理照 v0.2 定稿不動。

## 7. 非目標
不改 HTTP 直連路徑；不動熔斷∕租約∕407 憑證協定；不改任何站方回應處理；不在本 PR 動 daily cap 數值。
