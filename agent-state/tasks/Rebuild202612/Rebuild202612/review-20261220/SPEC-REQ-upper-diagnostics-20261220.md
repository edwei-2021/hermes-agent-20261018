# 設計需求報告（v0.4.2 程式對齊建議稿；v0.4 專家覆核增補，待 Hermes∕Ed 裁決）
# 上層渲染診斷：頁面層證據蒐集（L4 owns；L0 中性轉運）

日期：2026-12-20｜v0.4 原作者：H｜v0.4.2 增補：外部覆核建議（待 Hermes∕Ed 裁決）｜定案人：Ed｜覆核史：v0.2→外部專家 REVIEW（十點全採納，§0）→邊界同步 PRs **已合併**（egressd #6∕core #6∕datacore #1，2026-12-20 MERGED）
repo pin（本檔描述的正典狀態）：`hermes-egressd d365fec540fde50e0a5ba8f617f52ff08dfc6603`、`hermes-realestate-core 24ab59ae53c17ab4031326a075c2243996245b19`、`hermes-datacore 7f4795e272e30f88124bf8be6aebc2ba3d0c9dcd`
v0.3→v0.4 變更（契約本體 §4∕§5∕§8 未動）：① §0∕§9 標註已合併項；② 新增附錄 A（相關檔案 GitHub blob 位置圖，含各檔角色）∕附錄 B（預期實作落序：兩 PR∕CI job 歸屬∕順序理由）；③ §7 新增 Q7。
狀態：**v0.4.2 為對齊程式候選的建議稿；Hermes∕Ed 審定後才能凍結。原始證據的任務識別、allowlist 與保留期仍為採用前驗收項目。**
本文自含：不需要本專案以外的脈絡即可評審。所有模組路徑∕行號皆為實際 repo 內容。

## 0. 專家覆核採納對账（十點全數採納，無駁回）

| # | 專家意見（摘要） | 裁決∕驗證 | 落點 |
|---|---|---|---|
| M1 | `houses.db` 是 **L4 的實體庫**；L1＝`hermes-datacore` 通用約（opaque payload、域驗證在上層）；不得有房地產專屬欄∕診斷表 | 採納（`datacore/docs/SPEC.md:73,101` 實證） | §1、§4 |
| M2 | 「L0 不存 body/headers/cookies」是 **L0 預設稽核政策**（本層儲存決定），非全域禁令；上層執行個體經顯式開啟∕有界∕限權可存；**L0 代理憑證≠站方 session cookie** | 採納（與 Ed 分層定案同義：這是所有權問題，不是資料類型禁令） | §4 契約 1∕4∕5 |
| M3 | 四事件不夠：`Runtime.consoleAPICalled` 與 `Log.entryAdded` 是**不同事件**；改用帶版本 envelope（CDP method＋session/target/context 識別＋時間＋有界 params），L4 擁有解讀∕保留 | 採納 | §5 U1、§6 |
| M4 | `navigate()` **本來就發** `Page.enable`（`cdp.py:317` 已驗）；A1 應斷言「無**額外**指令＋對 pin 基準等價」；`Fetch.enable`∕`Network.enable` 照舊必須 | 採納（已驗行號；v0.2 A1 寫錯） | §8 A1 |
| M5 | `launch()` 現行先 `Target.setAutoAttach`（`cdp.py:215`）才註冊 handler（`:218`）；早段診斷需**先註冊再 auto-attach**、每個適用 target 在 `Runtime.runIfWaitingForDebugger` 前 enable；enable 失敗＝`diagnostic_incomplete`，不得報完整負結果；`Fetch.enable` fail-closed 最先∕准入獨立性不動 | 採納（已驗行號） | §5 U1、§8 A3 |
| M6 | 「同步 callback＋吞例外」約束不了延遲∕記憶體：只准**受信非阻塞收集器**（enqueue 有界記憶體）；CDP dispatch 內禁 IO∕網路∕等待；溢位計數∕標記 incomplete；flush 由 L4 在瀏覽器關閉後做，絕不在 L0 事件迴圈同步落盤 | 採納 | §5 U1∕U2、§8 A4 |
| M7 | grep L0 repo 證明不了零持久化（trace 可寫 repo 外）→ 查**設定的 sink 本尊**；匯出預設脫敏；受限原始檔不得附著公開 PR；regex 不能保證除盡 PII→用**植入已知機密**驗證 | 採納 | §5 U4、§8 A4∕A5 |
| M8 | 「18 卡」是一次觀測，不得作常駐驗收；**頁次制尚未實作**（現行 L0 main 仍逐 request 計價）→ 計價∕預算驗收以「實際部署中的政策」為準，頁次制 pin∕部署∕測畢前不得承諾「恰 1 頁次」 | 採納（重要 correctness 修正） | §2 註、§5 U3、§8 A6 |
| S1 | 已合併 `docs/q1-sinyi-20261220.md:25` 稱 L0 trace 收了 JS 例外∕console——那是清理前臨時 instrument；現行 main trace 僅 Network 域。修 historical 敘述，404∕18 卡證據不動 | 採納→**已合併**（core #6，§9-1） | §9 |
| S2 | 64KB `outerHTML` 前綴可能剛好漏掉故障點∕又含 PII：預設**結構化摘要**（選擇器命中數、節點∕屬性名稱分佈、script 數∕例外位置，不含文字值）；64KB HTML 片段改為顯式開啟的進階產物，含截斷標記∕內容雜湊 | 採納 | §5 U2、§8 A5 |

H 自查新增：`egressd/docs/CDP-TRACE-20261220.md:26` 殘留清理前文字「僅 `Network.*∕Log∕Runtime`」，與同檔 `:11`（Runtime∕Log 本層不經手）矛盾——**已合併修正**（egressd #6，§9-2）。

---

## 1. 系統背景：分層出口治理架構（M1 修正版）

自動資料蒐集系統（房地產公開掛牌資料）。設計約束：所有對外流量必經統一出口治理層，做白名單、速率控制、憑證隔離、稽核——對目標站保持**誠實、可解釋的人類節奏**。

| 層 | repo／元件 | 職責 |
|---|---|---|
| L0 出口治理 | `hermes-egressd` | 目的地白名單、速率∕並發∕配額∕准入、permit 生命週期、代理憑證隔離、**通用**網路稽核事實 |
| L1 通用資料核 | `hermes-datacore` | 通用池登記∕revision∕查詢約；`records(key,payload,…)` 的 **payload 為不透明 JSON**；域欄位定義∕驗證屬上層；**L1 不得有房地產專屬欄∕診斷表** |
| L2／L3 排程∕派發 | `opscore` | 排程槽、派送∕收執 |
| L4 蒐集業務（域層） | `hermes-realestate-core` | 適配器、渲染、解析、校驗、報表；**房地產實體庫 `houses.db` 是 L4 自己的存放執行個體**（經 L1 通用寫入約落地） |

渲染型蒐集路徑：`live_round` → `adapters.rows_sinyi_sale` → `managed_browser.render()` → L0 `cdp.ManagedBrowser`（自動 attach、`Fetch.enable` 先於 resume、准入在請求送出前）→ `proxy.py` 隧道 → 出口 → 頁面 JS 結果 → 解析 → L4 實體庫 → 報告派送。

## 2. 前因後果：催生本需求的事故（Q1）

**事故**：信義房屋「出售」源（SPA 站，列表由 JS 水合）連續多日回 0 卡，管線只報「0 筆」不報錯——沉默失效。
**診斷缺口**：「0 卡」有三成因，當時工具無法分辨——(a) 自家速率桶擋掉渲染必需子資源；(b) 站側不餵資料（404∕驗證頁）；(c) **資料到了但頁面沒渲染**（請求全 200、水合失敗∕DOM 改版∕選擇器失效——網路層完全看不出）。
**實測**：主因 (b)（站方列表 URL 城市段 `taipei`→`Taipei-city`，舊 URL 404，官方 sitemap 為證）、次因 (a)（逐 request 舊制下桶餓死 95 本子資源）。靠臨時手寫工具查了半天。
**已合併補救**：① L0 trace 記 Network 域事實（404∕攔截原因）＝定案 (a)(b)；② 頁次計價規格 v1.0 已凍結——**M8 註：尚未實作、未部署；本檔一切計價∕預算條款以實際部署中的政策為準**。
**本需求處理成因 (c)**：全 200 時只有頁面層證據（JS 例外、console、DOM）能定案；依分層原則，這類證據的**所有權∕存放在上層**——於是需要本設計。

## 3. 現行分層邏輯（As-Is）
- **L0**：准入＝`Fetch.requestPaused` 於請求送出前查桶→continue（放行）∕fail（未送出）；白名單；瀏覽器不持真實出口憑證；只控 outbound、不調節∕不改寫站方回應（無 `fulfillRequest`∕`getResponseBody`；隧道位元組对本層 opaque）。`launch()` 順序＝`Fetch.enable` fail-closed 最先；`navigate()` 現行已發 `Page.enable`。env 開啟的 trace 只收 Network 域元資料＝**本層預設稽核政策**（本層儲存決定，非對上層的禁令）。
- **L4**：每源一個 `rows_*()`＋「第一頁 0 卡→`SourceDegraded`」守衛；說得出「壞」，說不出「為什麼壞」——本需求。

## 4. 所有權契約（取代 v0.2 §4；專家 replacement 全文採納）

1. **L0＝共用網路機制**：治理目的地∕速率∕並發∕配額∕permit∕代理憑證∕通用網路稽核事實；**可**經可選、域中性 callback 在記憶體中**暫態轉運**瀏覽器事件；L0 對頁面層證據零持久化∕零解讀∕零聚合，不存房地產專屬 schema∕DOM∕逐源診斷產物。L0 自身 trace 欄位精簡是本地儲存決定。
2. **L1＝通用資料核**：池∕opaque payload∕revision∕查詢約；頁診斷預設不入 L1；本變更**無** L1 schema 提案。
3. **上層∕域執行個體（現 L4）**：決定診斷哪個源∕頁；擁有事件解讀、產物格式、保留∕存取∕匯出政策；**在任務顯式開啟且有界的前提下，可經治理 session 擷取 page HTML/body、站方 headers∕cookies**；可重用擷取函式仍屬上層所有且域中性。
4. **密鑰**：L0 簽發代理憑證∕governor 密鑰只留 L0，任何上層產物不得含；**站方 headers∕cookies 是上層任務資料**（進受限產物＝另行核准的擷取決定），但不得複製進 L0 執行日誌∕一般報表輸出。
5. **儲存模式**：預設＝結構摘要＋sanitized JSONL；選配**受限原始模式**＝獨立上層路徑＋任務識別＋欄位 allowlist＋檔案權限＋保留期限＋獨立脫敏匯出。本版原始證據限於六事件＋顯式 DOM 求值可得內容；**response body∕headers∕cookies 的治理擷取需後續獨立能力＋測試——本契約允許其將來的上層儲存，但 U1–U4 不聲稱已實作。無原始證據是預設值，不是設計定律。**

## 5. 需求 U1–U4（依 replacement contract 重寫）

```python
# L0 通用機制；sink 所有權在呼叫端
ManagedBrowser.launch(..., on_event: Callable[[dict], None] | None = None)
# envelope = {
#   "version": 1,
#   "method": "Runtime.exceptionThrown" | "Runtime.consoleAPICalled"
#            | "Log.entryAdded" | "Page.frameNavigated"
#            | "Page.domContentEventFired" | "Page.loadEventFired",
#   "session_id": str, "target_id": str, "context_id": str | None,
#   "params": dict,   # 暫態 CDP 參數；L0 永不持久化
# }
# L4 同步呼叫端；收集器綁一次受管渲染生命週期
render(..., diagnostic_sink: DiagnosticCollector | None = None)
```

**U1（L0 暫態轉運）**：無 sink＝基準行為∕指令序列與 pin 基準等價。有 sink＝注册上列**六事件**；listener 註冊先於 `Target.setAutoAttach`；在每個適用 attach target 上、`Runtime.runIfWaitingForDebugger` **之前** enable 對應 domain（Page 事件僅 page/frame 能力 target）；`Fetch.enable` fail-closed 最先、准入∕permit 結算獨立於診斷成敗。callback＝**受信非阻塞收集器**：只准 enqueue 有界記憶體，CDP dispatch 內禁磁碟 IO∕網路∕等待；dispatch 邊界捕獲 callback 例外→診斷錯誤計數＋標記 incomplete；domain enable 失敗＝記錄缺漏＋`diagnostic_incomplete`，繼續受治理流程，**不得**回報為完整負結果。envelope 附 session/target/context 識別，由 L4 過濾到請求的診斷 context。本契約**不支持**任意第三方阻塞 callback（隔離有界 worker 屬後續另案）。
**U1 增補（v0.4.1）**：上列事件數依 Q6 建議改為**六**。L0 的失敗計數不得只留在本層 log：`ManagedBrowser.diagnostic_status()` 回 `{enable_failures, callback_failures, dispatch_dropped, incomplete}` 的通用狀態，L4 在 close 完成後讀取並合併收集器的 dropped 計數。事件超過單件上限時丟棄並記 incomplete，不能以任意截斷的 dict 假裝完整；L0 不持久化事件內容。`CDPConnection` 既有 async handler 使用 `ensure_future`，診斷 callback 應為同步 `offer_nowait` 並在事件讀取邊界捕錯；close 應完成讀取／交接已到達的診斷事件或明示 incomplete，才允許 L4 宣稱證據完整。
**U2（L4 收集器∕產物）**：單次渲染範圍；提案上界 300 events∕單事件 8KiB∕總緩衝 1MiB（loopback fixture 校調後入附錄）；丟棄事件計數入檔。完成後用既有 `evaluate()` 取**結構化 DOM 摘要**（選擇器命中數、節點∕屬性名稱分佈、script 數∕例外位置；預設不含文字值）；顯式開啟才附 64KiB UTF-8 有界 HTML 片段（截斷標記＋內容雜湊）；求值失敗＝記錄為診斷失敗，**不得**呈現為「空 DOM」。產物在受管瀏覽器**關閉後**由 L4 flush 落盤 `<任務目錄>/diag/<源>_<時間戳>.jsonl`。callback 失敗不得影響 permit 結算、不得引發未治理重試。
**U2 增補（v0.4.1）**：DOM 求值在關閉前做，flush 在關閉後做；若導覽或求值拋錯，外層 `finally` 仍寫含 failure∕incomplete 的上層證據檔，並保留原例外供來源隔離。結構摘要只能標示改版線索，不能在 selector=0 時自動斷言「class 改名」。
**U3（觸發∕預算）**：僅手動∕CLI；一次導航；`SourceDegraded` 後不自動重試（防診斷流量放大成對站重複打點）；收集器不另發站外請求。預算∕計費依**實際部署的 L0 政策**量測；頁次制 pin∕部署∕測畢前不得承諾「恰 1 頁次」。
**U4（保留∕匯出∕脱敏）**：預設脱敏匯出遮罩任務指定之 PII∕機密欄位，永不含 L0 代理憑證；受限原始模式（顯式開啟）存 HTML∕事件資料於獨立路徑，與一般診斷 JSONL∕公開覆核材料分離，**不得附著於公開 PR**；治理擷取 API（body∕headers∕cookies）為後續獨立變更，本契約僅劃界。存放目錄∕權限∕保留期由擁有它的上層執行個體定義，不在 L0∕L1 共用碼。脱敏驗證用**植入的已知機密**（planted secrets），不宣稱 regex 能可靠移除任意 PII。

**非目標**：不新增第二條網路路徑；不自動開診斷窗；不改准入∕計價語意；不給 L0「理解頁面」的知識；本版不做 body∕headers∕cookies 治理擷取 API；不做 session 重放。

## 6. 會修改的程式模組
- **L0** `egressd_sidecar/cdp.py`：`launch(on_event=None)`；listener-before-autoAttach；per-target 診斷 domain enable（resume 前）；六事件 envelope 封裝＋可讀的 `diagnostic_status()`（enable∕callback∕dispatch 失敗計數＋incomplete）。`tests/test_event_transit.py` 加 B6，並沿用 `tests/test_sidecar_browser.py` 的 loopback fixture；A1–A4 對應閘測。
- **L4** `realestate/managed_browser.py`：`render(..., diagnostic_sink=None)` 透傳（同步入口不變）。**新檔** `realestate/render_diag.py`：DiagnosticCollector∕結構摘要∕落盤∕脱敏∕planted-secret 驗證。新增 `scripts/diagnose_render.py`：手動單次導航入口；現有批次掃描腳本不開診斷。**新檔** `tests/test_render_diag.py`：A2∕A5（含故意壞選擇器 fixture）。
- **明確不動**：`governor.py`∕`proxy.py`∕`ledger.py`∕`policy/buckets.yaml`、adapters 解析邏輯、L1 schema、准入∕permit 結算路徑、E1–E10 語意。

## 7. v0.2 四問收案＋Q5–Q7 裁決建議
v0.2 Q1–Q4 已依專家建議收案：envelope 化（Q1）、不注入自製 JS（Q2）、結構摘要為預設∕HTML 片段為顯式進階（Q3）、預設遮罩＋受限原始模式另行核准（Q4）。
- **Q5 裁決建議**：屬性**鍵名**分佈只能看見 `class`∕`id` 是否存在，看不出其值改名。整個 class∕id 集合的單一雜湊只能指出「某處變了」，不能定位容器，也容易被無關改動觸發。預設摘要保留 selector 命中數、候選列表區塊的標籤路徑∕節點數∕屬性鍵名、每個候選節點的 class∕id token 數與有界指紋；同一任務跨輪比較若要用指紋，採上層持有穩定金鑰的 HMAC 並保留節點關聯，不用裸 hash 充當脫敏保證。確定改了哪個 CSS 值，須明示啟用 L4 受限原始模式；本版程式輸出摘要證據，未做跨輪自動分類。未來上層比較若給出分類，也只能回報 `possible_dom_drift`，不得自動判定 class 改名。
- **Q6 裁決建議：納入 `Page.loadEventFired`，共六事件**。現行 L0 已監聽該事件供 `navigate()` 等待；診斷 sink 只是複用事件，不新增 `Page.enable` 或網路請求。`DOMContentLoaded`∕load 是時間里程碑，**不能單憑任一事件認定 SPA 水合完成**；A2 測 DOM 在指定 wait∕settle 後另行求值。
- **Q7 裁決建議：保留 `launch(on_event=...)` 的 L0 生命週期掛點，L4 每次 `render()` 建立單次 scope**。現有 `_render_one()` 每次 launch 一個瀏覽器、新 context、新 page、只導航一次，沒有目前必需的多頁切分。將 callback 改掛 `navigate()` 會漏掉此前的首發事件。未來若重用瀏覽器做多頁任務，先定義 L4 `render_id`＋唯一 context∕target scope，於導航前啟動、關閉後收口；只靠 `frameNavigated`∕load 不足以切分 same-document SPA 導航。多頁重用不是本輪實作驗收範圍。

## 8. 驗收閘（依 replacement 重寫；實作方案逐條對應）
| 閘 | 測試∕可觀測結果 |
|---|---|
| A1 基準 | 無 sink＝E1–E10 行為∕CDP 指令 trace 與 pin 基準等價（`navigate()` 現有 `Page.enable` 照舊；無**額外**診斷 enable） |
| A2 事件覆蓋 | 真 Chromium loopback 頁全資源 200＋故意拋 JS 例外＋`console.error`＋DOMContentLoaded＋load＋列表選擇器不存在；另用可控 CDP `Log.entryAdded` fixture 測 Log 轉運，**不假定 `console.error` 一定產生 Log 事件**；證據含 context/target 識別；任一來源不可用→`incomplete` 旗標；load 不代替渲染完成判定 |
| A3 早段順序 | 受控 auto-attach fixture 證：listener 先於 auto-attach 註冊、各適用 target 在 debugger resume 前完成 Runtime∕Log∕Page enable、`Fetch.enable` 仍最先 |
| A4 隔離∕有界 | 收集器拋例外∕超事件∕位元組上限：受治理渲染∕permit 結算照常；L0 通用 `diagnostic_status` 能被 L4 讀回並使產物 incomplete；溢位∕錯誤計數；close 後無未交接的已到達事件，或明示 incomplete；CDP reader 不被檔案 IO 阻塞；**檢查所有設定之 L0 sink 路徑（含 repo 外）**無頁面層資料；任意阻塞第三方 callback 不在本介面保證範圍 |
| A5 擷取∕匯出分離 | 植入電話∕token 之合成事件∕DOM fixture：僅現於顯式開啟的受限上層產物；預設∕匯出產物已遮罩；L0 代理憑證在上層產物零出現；核存檔權限∕保留期；UTF-8 截斷∕incomplete 狀態測；真實 headers∕cookies∕body 擷取測試歸「引入該能力的後續變更」 |
| A6 真站有條件閘 | 對現行信義 URL 開診斷窗：可解析輸出∕診斷完備性；**不假設固定卡數**；計價∕permit 依部署中政策核帳；「恰 1 頁次」待頁次制 pin∕部署∕測畢後另測 |

## 9. 文件∕代碼修正記錄（原待辦；已由邊界同步 PRs 於 2026-12-20 全數 MERGED）
1. ✅ `hermes-realestate-core/docs/q1-sinyi-20261220.md` historical 修正 → core #6（main `24ab59a`）
2. ✅ `hermes-egressd/docs/CDP-TRACE-20261220.md` 誤字 → egressd #6（main `d365fec`）
3. ✅ 「轉運 vs 不經手」措辭統一（CDP-TRACE∕trace.py∕ACCEPTANCE-SPEC∕ARCH-SPEC）→ egressd #6∕core #6
4. ✅ （連帶）`launch()` auto-attach 競態代碼修復＋競態回歸閘（CI B5）→ egressd #6；datacore L5 術語 → datacore #1
→ **本檔 v0.4 的 §3 As-Is∕pin 已反映上述合併後狀態；實作 PR 以 `d365fec`∕`24ab59a` 為基底，M5 的 listener 順序前提已由 B5 測試閘保護。**

## 10. 開放決策∕風險
- V1 收集器上界數值（300∕8KiB∕1MiB）＝提案，loopback 校調後入附錄。
- V2 結構摘要的具體欄位與指紋長度（依 §7 Q5 原則在實作 PR 固定並測試）。
- V3 治理擷取 API（body∕headers∕cookies）＝後續獨立變更，本契約僅劃界。
- 風險：診斷窗誤用為掃描通道（預算∕帳可追）；受限原始檔含 PII（任務 allowlist∕權限∕保留期∕不進公開 PR）；L0 介面蠕變（六事件∕envelope v1 寫入測試閘，擴充＝改規格）。

## 11. 參照
- 專家覆核：HERMES-UPPER-DIAGNOSTICS-REVIEW.md（2026-12-20；十點全採納如 §0）＋邊界同步套裝（三補丁已 MERGED，§9）
- `egressd/docs/CDP-TRACE-20261220.md`（main `d365fec`）；`realestate-core/docs/q1-sinyi-20261220.md`（main `24ab59a`）；`datacore/docs/SPEC.md`（main `7f4795e`）
- `review-20261220/SPEC-REQ-pageunit-20261220.md` v1.0（政策凍結、**未部署**——M8 已照此修正）
- CDP 文件：Runtime∕Log∕Page 域（chromedevtools.github.io/devtools-protocol）

---

## 附錄 A：相關檔案 blob 位置（pin＝本檔標明之各 repo main；「角色」＝對本變更的關係）

### L0 `hermes-egressd` @ `d365fec540fde50e0a5ba8f617f52ff08dfc6603`
| 檔案 | 角色 | 連結 |
|---|---|---|
| `egressd_sidecar/cdp.py` | **要改**：`launch(on_event)`∕envelope v1∕per-target enable（resume 前）∕錯誤∕丟棄計數 | https://github.com/edwei-2021/hermes-egressd/blob/d365fec540fde50e0a5ba8f617f52ff08dfc6603/egressd_sidecar/cdp.py |
| `egressd_sidecar/trace.py` | **不動**（本層 Network-only sink；實作後 L0 trace 仍必須 Network-only） | https://github.com/edwei-2021/hermes-egressd/blob/d365fec540fde50e0a5ba8f617f52ff08dfc6603/egressd_sidecar/trace.py |
| `docs/CDP-TRACE-20261220.md` | 契約措辭正典（已同步版，含「可經通用鉤子暫態轉運」段） | https://github.com/edwei-2021/hermes-egressd/blob/d365fec540fde50e0a5ba8f617f52ff08dfc6603/docs/CDP-TRACE-20261220.md |
| `docs/SPEC.md`（§13＋「診斷資料責任」段） | L0 元件邊界∕事件轉運∕代理憑證規則 | https://github.com/edwei-2021/hermes-egressd/blob/d365fec540fde50e0a5ba8f617f52ff08dfc6603/docs/SPEC.md |
| `tests/test_autoattach_order_review.py` | B5 競態閘（已合併；實作 PR 不得使其回歸） | https://github.com/edwei-2021/hermes-egressd/blob/d365fec540fde50e0a5ba8f617f52ff08dfc6603/tests/test_autoattach_order_review.py |
| `.github/workflows/ci.yml` | **要改**：新增 B6＝診斷轉運閘（同 B4∕B5 慣例；unit job importorskip） | https://github.com/edwei-2021/hermes-egressd/blob/d365fec540fde50e0a5ba8f617f52ff08dfc6603/.github/workflows/ci.yml |

### L4 `hermes-realestate-core` @ `24ab59ae53c17ab4031326a075c2243996245b19`
| 檔案 | 角色 | 連結 |
|---|---|---|
| `realestate/managed_browser.py` | **要改**：`render(..., diagnostic_sink=None)` 透傳（同步入口不變） | https://github.com/edwei-2021/hermes-realestate-core/blob/24ab59ae53c17ab4031326a075c2243996245b19/realestate/managed_browser.py |
| `realestate/render_diag.py` | **新檔**：DiagnosticCollector∕結構摘要∕落盤∕脱敏∕planted-secret 自測 | （新增於實作 PR，合併後補 blob） |
| `scripts/diagnose_render.py` | **新檔**：單次手動診斷入口，接受 URL、selector、受限任務輸出目錄 | （新增於實作 PR） |
| `scripts/live_round.py`∕`live_matrix.py` | **不動**：批次掃描入口不接診斷開關，避免一次觸發多頁 | （既有檔） |
| `docs/ARCH-SPEC-20261219.md` | 邊界正典（「診斷證據層級」段已同步） | https://github.com/edwei-2021/hermes-realestate-core/blob/24ab59ae53c17ab4031326a075c2243996245b19/docs/ARCH-SPEC-20261219.md |
| `docs/ACCEPTANCE-SPEC.md` | 驗收紀律（「可選上層診斷」段已同步） | https://github.com/edwei-2021/hermes-realestate-core/blob/24ab59ae53c17ab4031326a075c2243996245b19/docs/ACCEPTANCE-SPEC.md |
| `docs/q1-sinyi-20261220.md` | 事故∕historical（已修正版） | https://github.com/edwei-2021/hermes-realestate-core/blob/24ab59ae53c17ab4031326a075c2243996245b19/docs/q1-sinyi-20261220.md |

### L1 `hermes-datacore` @ `7f4795e272e30f88124bf8be6aebc2ba3d0c9dcd`
| 檔案 | 角色 | 連結 |
|---|---|---|
| `docs/SPEC.md` | opaque payload∕validator 契約（本變更**不動**、無 schema 提案） | https://github.com/edwei-2021/hermes-datacore/blob/7f4795e272e30f88124bf8be6aebc2ba3d0c9dcd/docs/SPEC.md |

政策∕脈絡文件（本專案工作區）：`SPEC-REQ-pageunit-20261220.md` v1.0（頁次制，凍結∕未部署）、`sinyi-trace-20261220.jsonl`∕`stage1-20261220.json`（Q1 證據）。

## 附錄 B：預期實作落序（v0.4.2 裁決後執行；兩個 PR、有先後）

**PR-1（L0 `hermes-egressd`）——先**
1. `cdp.py`：`launch(on_event=None)`；envelope v1 逐欄照 §5 介面；六事件注册；per-target domain enable 於 `Runtime.runIfWaitingForDebugger` 前；callback 只準同步 enqueue；dispatch 邊界捕錯∕計數，`diagnostic_status()` 可讀；close 交接已到達事件或標 incomplete；`Fetch.enable` fail-closed 順序不動。
2. 新增 `tests/test_event_transit.py`（unit job 可在頂部 `pytest.importorskip("websockets")`）：A1（無 sink＝指令序列與基準等價）、A2 六事件各一、A3（enable 於 resume 前、Fetch 最先）、A4（callback 拋錯∕超界→渲染∕permit 結算不受影響、L4 可讀 incomplete、reader 不阻塞；設定的 L0 sink 路徑零頁面層資料——用 tmp fixture 覆寫 env 設定值查**本尊**，非 grep repo）。
3. `ci.yml`：在已有 `[dev,browser]` 與 Chromium 的 **browser job** 新增 **B6**。五支 B6 案例（含真 Chromium）執行 `pytest --junit-xml=event.xml` 後用 `tools/check_diagnostic_junit.py`（本覆核提供實檔）硬斷言測試數不少於宣告值、skip=0、failure=0、error=0；unit job 的 `importorskip` 只是依賴分流，**不能**被算作 B6 綠燈。B6 還須有一支真 Chromium／127.0.0.1 fixture 的事件通道測試，避免全由 fake CDP 過關。
4. 全量測試＋E1–E10＋B4∕B5∕B6 真正執行且全綠→Ed 合併。PR-2 的純 L4 草稿與 fake collector 測可先準備；跨 repo 整合與合併須等 PR-1 的固定 SHA。

**PR-2（L4 `realestate-core`）——後，基底＝PR-1 合併後 main＋`24ab59a`**
1. `managed_browser.render(..., diagnostic_sink=None)` 透傳；綁定一次受管渲染生命週期。
2. `render_diag.py`：DiagnosticCollector（上界 300∕8KiB∕1MiB∕丟棄計數）；結構 DOM 摘要 via 既有 `evaluate()`；顯式 64KiB HTML 片段（UTF-8 截斷＋雜湊）；脱敏以 planted secrets 自測；受限原始模式開關；**瀏覽器關閉後**才 flush 至 `<任務目錄>/diag/`。
3. 新增 `scripts/diagnose_render.py`：手動 URL＋selector＋任務目錄，單次呼叫 `render()`；預設不啟用，既有批次掃描入口維持原行為。
4. `tests/test_render_diag.py`：L4 unit job 用離線合成事件（不 import L0 sidecar）驗 A5、失敗路徑 flush∕redaction。**另設必要整合閘**：checkout PR-1 已合併的 L0 固定 SHA，於獨立 browser/fixture job 安裝 L0 browser extras，127.0.0.1 頁故意拋錯且 console 有值，經真 `ManagedBrowser`→L4 collector→close→上層產物，驗證真頁面會產生的 Runtime 例外∕console、Page 里程碑、DOM、`diagnostic_status`∕permit 結算∕L0 sink 零頁面資料。`Log.entryAdded` 另以可控 CDP 事件測試；不可將真頁面的 `console.error` 當成 Log 事件保證。不得把 fake-only unit 視為跨層驗收。真站 A6 由 H 手動執行，不假設卡數、依部署政策核帳；公開 PR 只附脫敏摘要。
5. 合併閘＝必要 CI 終態綠＋讀回；**運轉啟用閘**＝手動 A6 證據另行確認。真站波動不得讓 CI 假綠，也不把單次真站結果寫成固定卡數契約；預設診斷關閉。

依賴理由：PR-2 整合測試需 PR-1 已合併的透傳介面；分開可使 L0 中性性閘（A1∕A4∕B6）獨立重跑。PR-2 可提前準備，最終驗收必 pin L0 merge SHA。上線後預設＝診斷關閉、僅手動開啟。
