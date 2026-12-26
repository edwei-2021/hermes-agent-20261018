# L0 egressd 設計定案（外部審查修訂輪產出）

改 egressd 程式、SPEC 或測試前逐條核對；實作與 `docs/SPEC.md`（v0.3＋）必須一致。

## 熔斷狀態機
- **過期探測隔離**：全桶同時只認一張 `active_probe_id`。探測證被租約回收後，遲到的歸證（含 200）一律走 `probe_stale`——只計 counters＋發稽核，**絕不动當前熔斷**。否則舊探測的 200 會誤關新熔斷（真 bug 路徑：A 被回收→B 拿 429 重熔→A 的 200 遲到→熔斷被關）。
- **到頂 give_up**：raw 冷卻 ≥ max_s 的那一刻起 `give_up=True`，停止一切自動半開探測，`retry_after_s` 一律 null，只有人工 `breaker_reset` 可清。指數升級公式套 jitter 後仍須 `min(raw·(1+jitter), max_s)`——jitter 不得把冷卻頂破 max_s。
- **protected 桶**：熔斷期間 `retry_after_s` **一律 null（含冷卻期內）**，不是「出冷卻才變 null」。protected 與 give_up 在 precheck 合併成同一 early-return（都回 -1.0→null）。
- 熔斷 fail-closed 到 48h＝政策不是 bug：寧可停工等人工。

## 雙 socket 分權（不做 token 鑑權，單機單用戶模型）
- 資料面 0660：`acquire/complete/state/domains/health`；管理面 0600（預設 `<socket>.admin`）：`breaker_reset/policy_get/shutdown/health`。
- 合法方法出現在錯誤的面 → `method_not_allowed`（不同於 `unknown_method`）；**拒絕≠執行**——測試要斷言拒絕後 daemon 仍活（health 可達）。
- 客戶端讀域名冊走資料面 `domains`（只回域名冊，不外洩政策全文）；`policy_get` 只在管理面。
- **listen backlog 必 Explicit 設**：socketserver 的 Threading*Server 預設 `request_queue_size=5`，平行 worker 同時 connect 一旦超過即 EAGAIN／BlockingIOError，症狀是偶發「連不上 daemon」而非治理拒絕。正典：`request_queue_size=128`（threading-accept 秒清佇列，128 只涵蓋瞬時敲門突發）。回歸測試用 Barrier 讓 ≥24 個 client 同時 connect 全過，並暫改回 5 驗證會紅才算釘住。

## 客戶端契約
- **逐跳領證**：一律 `allow_redirects=False`，每跳用當下 URL 現讀域名冊→定桶→領證→歸證才准發下一跳（上限 5 跳）。域名冊**不做客戶端快取**——政策熱重載要即時生效。
- **明示 bucket 不能繞過域名冊**：與推得的桶不符 → `bucket_mismatch`，不領證不發請求；只有 `infer_bucket=False`（明示放棄驗證）才准任意桶。
- **歸證失敗不靜默**：成功請求後 complete RPC 失敗 → 拋 `EgressComplete`；例外路徑歸證失敗仍以原網路例外為主（stderr 留痕）。RPC 逾時取 `max(rpc_timeout, request_timeout+10)`——RPC 不得比請求先逾時。
- 未在册主機預設拒發（政策檔＝白名單）。

## 政策驗證（啟動即拒，宁可不開）
- 整數欄位（burst/concurrency/trip_count/daily）見小數**直接拒絕**，不 `int()` 無聲截尾；布爾不當數字。
- `jitter` 上界 **exclusive**（[0,1)）；`daily` 省略或 null＝不限，給了就必須是合法整數。
- `base_s ≤ max_s` 以**生效合併值**（全域預設＋桶級覆寫）驗證，不是只看桶內那幾行。
- 啟動非法 → exit 2；熱重載非法 → 保留舊版續服務＋稽核。狀態損壞 → exit 3（見下節），與 2 分開。

## 狀態持久化（H0-02，Ed 准 A 案；SPEC §6.6）
- **模型**：只追加日誌（journal）＝唯一真相，記憶體態只是快取；快照僅為加速重啟。重啟＝載快照＋重放 `seq >` 快照邊界的事件——**seq 過濾是防雙計的唯一防線**，任何新事件型別的重放分支都必須冪等（duplicate/已結案 → no-op）。
- **落盤強度**：所有決定（領證/歸證/拒絕/限流/租約回收）在**回包之前** write＋flush；熔斷轉換（open/close/halfopen/reset）加 **fsync**——熔斷是風暴成因，生死事件零誤差；daily 用量允許斷電少最後幾十筆。
- **時間基底**：runtime 用 monotonic，落盤一律換算 wall（重啟後 monotonic 基準歸零）；桶水位（tokens＋補充基準）也要隨事件落盤，否則重啟後令牌无限回复。
- **單寫**：state-dir 內排他 flock，第二實例 exit 3 絕不雙寫；鎖由 OS 在程序退出自動釋放，崩潰無殘留。
- **fail-closed**：快照破損或日誌**中間**非法 → `state_corrupt` 稽核＋exit 3（不猜、不覆寫、不擦除）；唯一寬容＝末行無換行（寫一半被 kill）→ 丟末行＋`journal_tail_dropped` 續啟。
- **壓實**：>50,000 行或快照舊於 900s → tmp→os.replace 原子換檔＋截日誌；優雅關機＝完整快照＋截日誌（重啟零重放）。
- **相容**：未給 `--state-dir`（空字串）→ `NullStore`，行為與無持久化版完全一致——新層不得讓既有測試/部署被迫開啟持久化。
- 落盤內容僅計數/時間/permit id，零 URL 零個資；目錄 0700。

## 測試法（全部 127.0.0.1，零碰外網）
- **跨主機重定向**用兩條假站：`127.0.0.1`→桶A、`localhost`→桶B（同一 host 無法測跨桶跳轉）。重導到未註冊主機時斷言第二站 hits 不增＝零位元組外出證明。
- 測試 harness 依方法名**自動路由** admin-only 方法到管理 socket（call site 不動），另留顯式 admin 參數測錯誤面。
- **稽核事件覆蓋測試**：每個 emit() 的事件型別都必須被某個測試實際觸發過——從未被觸發的事件型別＝那條路徑根本沒測到。崩潰/超時這類難達事件用縮短 lease、截斷 body、monkeypatch RPC 觸發。單寫鎖拒啟、狀態損毀這類崩潰路徑事件用獨立測試檔以真實崩潰情境實測，不硬塞進主覆蓋測試。
- **崩潰重啟測試**：harness 要有 `kill9()`（SIGKILL 繞過一切清理）＋`reopen()`（同 socket/policy/audit/state 路徑再起）。stale socket 不是問題——bind 前 unlink；測在途證跨重啟要先把 lease 拉長（CLI 全域覆寫），否則 reaper 先收走變假失敗。
- 壓實/快照這類「reaper tick 才觸發」的邏輯，單元測試直接呼叫 compact 函式模擬 tick——檢查發生在 append **之前**，靠等 tick 或湊事件數會差一。
- 同行程內要模擬「重啟」（換 Governor 讀同一 state-dir），先 `store.close()` 讓出 flock，否則第二個實例被單寫鎖擋死。
- 改校驗規則或方法白名單前，grep 規格∕測試∕客戶端三處 call sites 同步改（口徑不同步最常在測試層才爆）。
- **熱重載只由寫路徑觸發**：`gate_state` 是唯讀 RPC、**不觸發政策重載**——`rewrite_policy` 換檔後必須呼叫會觸發重載的方法（如 `state`）再斷言新速率，否則斷言打的是舊政策（徵兆＝改過 rate 卻看到舊值）。
- **閾值型斷言（如「>64 queued」）不得貼邊**：慢 runner 上峰值恰好踩在邊界＝必現 flaky。正解＝用速率差造穩態峰值——註冊等待者期間用慢補水（每秒 ~1 token）讓峰值離邊界足夠遠，斷言完成後再換快補水放乾隊伍。
- **客戶端類別正典**：領證客戶端＝`EgressClient`；`EgressPolicy`∕`EgressRetryAfter`∕`EgressBlocked`… 全是**例外類**（各有 `class_` 欄），名字相近勿混用（`EgressPolicy(sock)` 會拿 `EgressError.__init__` 構造直接 TypeError）。
- **政策鍵名以 `egressd/policy.py` 的 KEYS 常數為準，勿憑提案文字**：桶層權重鍵＝`gate_weight`（非 `weight`）、`egress_gate.max_waiters_total` 上界 488（派生值，512 即被 fail-closed 拒啟 rc=2）、未在册主機客戶端本地拒因＝`no_bucket_map`。新測例政策檔開跑前先用真 daemon 驗證可啟動。

## 域名正規化正典（IDN∕中文域名入冊）
- 登記端（policy 載入）、比對端（daemon `_match_domain`）、客戶端本地硬閘**必共用同一正規化函數** `host_to_ascii`（去空白∕去尾點∕lower∕逐標籤 IDNA ToASCII）——三處各寫一份＝演算法漂移的來源。
- 登記：萬國碼鍵正規化成 ACE（`xn--…`）入冊；無法正規化∕非法∕非正典 `xn--` 標籤＝`PolicyError` 拒載；兩鍵正規化後碰撞＝`PolicyError`（同域雙形登記＝靜默遮蔽，比報錯壞十倍——「誤登＝無聲永不命中」正是要消滅的失效模式）。人類可讀原文放政策檔註解。
- 比對：無法正規化的 host＝未在册→拒發（fail-closed）。
- **stdlib 坑**：`encodings.idna.ToASCII` 無 `strict` 參數（py3.14 TypeError），且**不驗證既有 `xn--` 前綴內容**（`xn--!bad` 原樣放行）→ 對 `xn--` 開頭的標籤必自做 round-trip 驗證（`lab[4:].encode("ascii").decode("punycode")`＋重編碼比對∕空 suffix∕非正典＝拒），否則允許永久命不中的鍵入冊。
- 已知邊界：stdlib IDNA（2003∕nameprep）對極少數邊界標籤（如 `ß`）與 Chromium UTS-46 可能不同形，此類域入冊前另行評估。
- **改正規化邏輯的恒等證明**：改動前後對現行政策檔跑 `load()` 比 sha 逐字相同（`git stash` 取舊碼算基準）。注意 **`policy.load()` 回 `(policy, sha)` 元組**，daemon 的 `policy_sha`＝元組第二項，不等於 `canonical_sha256(policy)`（另種演算法、值不同）——比錯對象會誤報「政策變了」。
- 全域閘線上狀態用 unix socket RPC 實查（`curl --unix-socket <sock> http://localhost/rpc -d '{"rpc":"state"}'` 讀 `gate` 段），勿從日誌推測：全域閘停用時稽核仍会出现 `gate_granted`∕`gate_waiter_timed_out`＝桶級排隊機制的進出帳事件，非全域閘動作。

## 子資源攔除∕帳務誠實（sidecar CDP 層）
- 計費正典：**請求從未發生就不得計它**——客戶端宣告攔除的 CDP `resourceType` 在 `_on_paused` 最前段直接 `Fetch.failRequest{errorReason:"BlockedByClient"}`，在領證與帳務**之前**：不進佇列、不領證、不計費、不產生 deny。被攔除表態後灰度 deny 應恆 0，非 0＝異常訊號。
- **Document 永不擋**（擋了＝頁面打不開，不是省額度）。
- 攔除由客戶端宣告（L0 不存個案需求）：env 開關→`block_resource_types=("Image","Font","Media")`；預設未表態＝行為逐字節不變（與 page_unit 同款雙閘）。
- 新測放 unit 層用合成 CDP 事件假件，不動 browser job 的發布閘。

## 全域閘調度器（l0.2）實作鐵則
- **時鐘單一注入基準**：引入 `Governor(clock=...)` 後，grep 全模組 `time.monotonic()`∕`time.time()` 殘留必須為 0——桶建立時的 `last_refill`、GateState 水位基準、租約期限、journal 事件時間戳、reaper 全走同一支注入鐘（StateStore∕GateState 都要收 clock 參數）。假鐘混實鐘＝時間差變負∕巨大→桶被抽乾，症狀是第一張證就 `rate_exhausted` 且 `retry_after_s` 出現數萬秒怪值。測試假鐘故意選偏離實鐘 epoch 的定值，讓跨鐘污染必爆而不是碰巧過。
- **加權公平測例的前提＝持續積壓**：AAABAAAB 型斷言只在各桶佇列全程不空時成立（契約只承諾 continuously locally eligible）；單輪 burst 後游標改踩別桶，图案必變。測試紅時先核對前提是否違反契約明文，紅在測試端就修測試前提，不調調度器遷就測例。
- **執行緒化調度的測法**：`Condition.notify` 要求持治理鎖→鎖用 `RLock`（測例∕外層持鎖呼叫內部函式才可重入），調度器私有函式自備持鎖或呼叫端持鎖二者擇一寫死；終態斷言直接持有等待者物件參照（state∕result）而非 RPC 輪詢；同佇列寫入用同步構造，勿另起執行緒（排程噪音讓桶不確定）。
- **政策上下界改動會翻轉測例好∕壞值**：放寬∕對齊邊界後，舊測例的「壞值」可能變成合法值轉紅——改政策常數時同步 grep 政策測例更新壞值集，紅綠基線不可為求綠而放宽。
- 契約正典拒斥的鍵（如 `egress_gate.enabled`——出現即啟用）不得出現在任何測例政策檔，l0.2 驗證器未知鍵即拒。

## 介面版本
- `health`∕`policy_get` 回 `interface_version`（現值 `l0.1`）；介面升級採「只加不改不刪」，上層啟動時核對。
