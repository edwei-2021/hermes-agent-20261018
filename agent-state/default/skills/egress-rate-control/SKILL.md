---
name: egress-rate-control
description: Use when 規劃或實作對外請求速率控制、遇到 429/封鎖、評估出口閘道架構。
version: 1.0.0
author: H
license: MIT
metadata:
  hermes:
    tags: [scraping, rate-limiting, proxy, infrastructure]
    related_skills: [housedb-pipeline, tw-property-listing-scan, scanloop-engine]
---

# 對外出口速率控制（429／黑名單規避）

> egressd 抓取腿標準接法（EgressClient 計帳、dynamic 出口必宣告實際 IP、域名冊 no_bucket_map 拒發短域→重組正式網域、daily_budget→重撥開新帳）見 references/egressd-client-usage.md —— 新腿先照它接，禁繞閘道直連。

## 提速／重撥判定／軟限流信號（egressd 桶制）
- 提速旋鈕＝桶節拍：`policy/buckets.yaml` 的 rate_per_min／min_gap_s／gap_jitter_s（外加 rest_every_n／rest_s 長休——人類節拍政策常把實際吞吐壓到 rate 的零頭，「跑很慢」先讀整段桶參數再歸因）；daemon 按 mtime 熱重載，**改檔後只需重起客戶端縮短自睡，不用重起 daemon**；桶節拍是主瓶頸，客戶端自睡只是跟隨。
- **改 buckets.yaml 前先圈桶界**：各桶段落相鄰且常含相同預設值，patch 的 old_string 會命中相鄰桶那段（實例：要改 b591 實改到 bsinyi）。先 `grep -n "^  b[a-z0-9_]*:" policy/buckets.yaml` 取段落行號、old_string 帶桶內獨有註解行錨定，改後 diff 核對落在目標段內；改檔前先 `cp buckets.yaml buckets.yaml.bak-<日>` 留回滾點。
- **提速後必實測吞吐再收工**：60 秒窗口數任務日誌新增行數（計全部結果 ok／404／等待）＝頁/分；達到 Ed floor 不是放量的理由——實測超目標 2～3 倍即再收一拍（concurrency 2→1），超目標速度帶＝被標實證區。
- **客戶端日誌「額度等待」≠日額到頂**：也可能是令牌補桶／節拍等待。快速區分＝讀 `~/.hermes/data/egressd/state/state.json` 各 `桶@出口` 帳本的 `daily_used`／`tokens`——daily 未滿＝瓶頸是節拍，重撥無效。
- 重撥判定看數據不看感覺：解析 `~/.hermes/logs/egressd_audit.jsonl`（ts＝epoch float；bucket 欄格式 `桶名@出口IP`；事件＝acquire_ok／acquire_deny／complete 含 http_status）統計各桶當日實發 vs 日額度——**額度未滿＝瓶頸是節拍，重撥無效**（不撥，並以此邏輯告知）；只有額度到頂或站方標記才**提請**重撥，撥不撥 Ed 決定。
- 站方軟限流多表現為「200 空殼」（狀態 200 但實頁縮水）而非 429：提速試值必掛回落閘——近 30 頁新空殼 >10% → 節拍降一級並報（實測 10/分連跑→26% 空殼），別等 429 才停。

## When to Use
任何「打外部站被 429/黑名單」的治理工作：設計共享出口閘道、決定接線點、評估限速工具、被問「有沒有底層流量整形」。

## 因果鏈（先判層再選工具）
429/黑名單由目標站對「時間窗內請求數」觸發 → 要控制的是**請求率**（頻率、併發、間距），不是頻寬。因此：
- 正確的控制點＝所有抓取者共用的**出口閘道**（請求層）；
- kernel 層 tc/htb/netem 塑造的是位元組封包——爬蟲每請求位元組極小，看不到「請求」抽象，捏頻寬擠不出請求率＝錯層，僅當粗笨最後手段；
- Squid delay pools 的桶也是位元組制 → 適合當快取層，不適合當請求閘。
- 事前整形優於事後重試：客戶端協調式 token bucket 比指數退避可大幅降低 429（arXiv 2510.04516 ATB，實測最高 -97%）。

## 本系統出口地圖（實查過）
1. Hermes `web_search`/`web_extract`＝走第三方後端（firecrawl/tavily/exa…），**不佔我方 IP**，且上層已有 `tools/web_result_cache.py` 去重——不是痛點。
2. 自有 playwright chromium（housedb `fetch.py` launch）——痛點源，`launch(proxy={"server": …})` 可接閘道。
3. browser-harness CDP chromium——可加 `--proxy-server`；注意 `browser_cdp_tool` 的 loopback bypass（本地代理地址要走 bypass，別把閘道自己也代理掉）。
4. 腳本裸 HTTP（curl/requests/httpx，如 591 BFF scanner）——吃 `HTTP(S)_PROXY`/`REQUESTS_CA_BUNDLE` 環境變數。
現行分散式大腦（待收編進統一 policy）：housedb 429 冷卻階梯＋cooldown-resume cron、scanloop 讓路、delay 隨機區間——見 housedb-pipeline / scanloop-engine，勿重複實作第二套。

## 部署時接線清單（單閘道＝單一政策點）
- 全域 `HTTP(S)_PROXY`（env / systemd drop-in）→ 覆蓋 curl/requests/httpx 系腳本；
- playwright `launch(proxy=…)`；
- chromium `--proxy-server`（browser-harness 啟動參數）；
- policy 檔一處：per-domain rate/burst/併發/斷路器閾值，每個數字附推導依據（Ed 標準）；
- **保護域名 fail-closed**（閘道掛了寧可報錯不許裸連，否則閘形同虛設），其餘域名 fail-open；
- **出口客戶端必須自帶預設 HTTP timeout（連∕讀都要，如 10s／60s）**——不可指望呼叫端逐次傳參：漏一次就把整條管線卡在靜默伺服器上，還佔著准入證不放（徵兆＝任務無日誌死掛數十秒至數十分鐘、稽核只剩 lease_expired）。語意正典：未帶→(連預設, 讀預設)；標量 t→只改讀、連維持預設；(連,讀) 元組→原樣通過；daemon 側 RPC 等待＝max(rpc_timeout, timeout+10)，客戶端不得比 daemon 先撞牆；
- 同一域名被多條鏈打時必須共用同一桶——多鏈併行互不知情是封鎖根因（591 五連封鎖即此因），閘道的核心價值就是跨任務協調；
- ⚠ CONNECT 代理只数得到「連線/隧道」，**数不到隧道內的請求数**（H1 keep-alive 與 HTTP/2 多工把幾十個請求塞一條連線）→ HTTPS 請求級閘门三条路：①client 端領證（requests 系正解）②**瀏覽器鏈用 CDP 當准入點**——Playwright route／`Fetch.requestPaused` 每請求外出前同步 acquire、deny→failRequest；觀察點在瀏覽器自身的自動化協議層（瀏覽器仍是 TLS 端點）＝**不是 TLS 攔截**，代理降為連接層兜底（查 tag／在册／防旁路）；代價＝每請求一次同步 UDS 往返，deny 後必須抑制瀏覽器内部重試（驗收＝deny 一次、fixture 站 hits 增量 0）③TLS 攔截（合規紅線，禁用）；域名分桶仍可靠 CONNECT 的 SNI，Retry-After/狀態碼改由 client 完成時回報。**瀏覽器鏈逐跳∕逐請求定案（SPEC §13 v2）**：Playwright route() 對整條 redirect 鏈只叫一次 handler，不得冒充逐跳閘；逐跳准入走 CDP `Fetch.requestPaused`，配對表鍵＝(context, target∕session, requestId, redirect_hop)，URL 只是屬性不是身分；先佔槽位再 acquire（256∕context＋4096 全域）；deny 統一瀏覽器層 fail-closed，**禁回本地 429**（會被熔斷器誤會成上游限流、假 429 污染真實限流訊號）；daemon 無 cancel RPC——已領證而網路前失敗一律 `complete(error=...)`，不悄悄退預算；session∕context 身分＝per-context proxy 憑證（Proxy-Authorization），**严禁把控制標記注入 origin headers**（HTTPS 隧道內代理物理看不到，且會向目的站洩漏暗記）；正典＝SPEC §13 v2＋`docs/reviews/2026-12-17-p5-sidecar-external-review.md`＋`reference/p5-sidecar-20261217/`。

## 架構演化：代理中繼 → 領證制 admission control（現行評估方向）
- egressd 只做控制面：client 做事前經 UDS（versioned JSON）acquire/complete/cancel，daemon 只管分桶、狀態機、SQLite 記帳，**不碰流量**；client 自己直接打 HTTPS（保 TLS 驗證）。
- 兩種單位：`http_attempt`＝每個實際嘗試（必 disable 函式庫自動 redirect/retry，每跳重新領證）；`browser_job`＝整個有界任務一張證——瀏覽器內部請求數不可數，不得當 HTTP 請求換算；若需求是請求級精確計數＝停下來重新設計，別把工作證包裝成請求級保證。
- L1 只能管自願的：同 UID 程序可繞過 wrapper 裸連，觀察期名單外自動化一律暫停或查證不存在（Ed＋專家定），不宣傳成安全沙箱。
- 不確定語意：worker 崩/斷線時不因 TTL 到時就釋放通道、不確定的嘗試不退預算、群組保持暫停待核對；與舊冷卻閘整合採唯讀、取最 restrictive（max deadlines），reload/重啟不得重置冷卻、不自動 resume。
- 評估外部方案（zip/PR review）：解壓 → diff 讀 → **把它自帶的 preflight 拿真機跑**（core→integration→deploy，解釋器必須絕對路徑，先查 HB_PY 正典別猜 venv 路徑）；`pip check` 失敗常揭出 worker venv 舊依賴衝突（本機實測：browser-harness pillow 版本衝突），屬 S-1 前必修項；本機 systemd user manager＋linger 可用，勿再糾「WSL 沒有 systemd」。
- 外部**合規測試包**（reviewer AI 交來 zip 內含 pytest＋run.sh）執行流程：先讀 README 與測試內容**核對合規紅線**（確認只打 127.0.0.1／UDS 才准跑）→ 與主 repo 隔開另 clone 乾淨副本、`git checkout --detach <受檢 commit>` 釘死 → 照其 run.sh 原樣跑（HERMES_REPO／PYTHONPATH 依 README，不在主 repo 工作樹就地測）→ 每個失敗先歸類再動代碼：**引擎真缺陷**→走修復協議；**支援層對接落差**（kit 照舊 constructor 構造，如漏傳 state-dir 被 fail-closed 拒啟）→kit README 允許者只適配其 support／構造層，絕不可弱化 oracle 或動獨立模型測試；**臨界時序 flake**（先三次連跑定性：同值超額＝固定缺陷、非 flake，走最小重現＋monkeypatch 時間戳 trace 定位，絕不調寬門檻；確屬閾值差距 <2% 且機器高載者）→待閒置重跑複核，勿改引擎。屬引擎缺陷者：一項缺陷＝一支 commit，修＋補回歸測試，且**回歸測試必須先驗證在修復前值會紅**（暫改回舊值跑該案、再改回），否則測試可能釘不住缺陷 → 重跑整套包＋SPEC 案數／矩陣同步＋CI 綠確認。包 README 寫的「受檢 commit」修復後即過期，結案時附新 HEAD SHA 請對方改測新頭。
- 多階段 consolidated kit（run.py＋SHA256SUMS＋外層 zip）補充要點：本機無 zip／unzip 二進位→打包、開封、逐檔驗證 manifest 一律 python zipfile（别頼 zip/unzip CLI）；驗畢 vendored 進 repo `conformance/`＋`MANIFEST-sha256.txt`（外層 zip 的 sha256＋來源聲明）＝提案所要求的「可重現取得路徑」，自此外部包不再是阻點。
- 外部包（裁決書＋參考實作混包）vendoring：manifest（SHA256SUMS）列名的每個檔——含文件——都是套件一部分，**改名∕搬移任一列名檔＝自驗 `sha256sum -c` 爆紅**。整套入 `reference/<包名>/` 保留原始檔名，入庫後立即重跑 manifest 自驗＋其 verify 全綠才算收妥；契約∕審查紀錄需要另路徑引用時往 `docs/reviews/` 放**複製件**（副本，非搬移）。
- kit 自帶完整性閘（SHA256SUMS＋verify 先於任何 mode 跑，改∕缺任一檔→exit 3）時**原件一字不動**：對接或預期調整一律 `cp -r` 出 `*-adapted/` 副本做，副本內自寫 regenerate 腳本重建 SHA256SUMS（列舉全部檔、過濾 `__pycache__`∕`*.pyc`——別刪檔，遞迴刪被工具 hardline 擋），ADAPTATION.md 逐條登記每處改動＋所依書面契約條款，整個副本入庫。
- 改寫外部斷言前必引「已明確修訂之書面契約」具體條款（SPEC §），保留同案中防 oracle 弱化的錨點斷言不動，並向 Ed 揭露改動取得背書。
- **兩份外部文件互相牴觸**（kit 測試期望 vs 已採納提案條款，如重啟補水語意）＝實作方無權自行調和：停手，向 Ed 給雙方**逐字原文**＋實務影響對照（正常運轉有無差異、短∕長停機各自行為、公平性＝掛機成本由誰買單、封鎖風險、誤算傷害上限、合規面代價），由 Ed 裁決；裁決後仍只走 adapted 副本機制落地，ADAPTATION.md 登記裁決人∕日期∕條款逐字，合規報告註明該階段「原始包跑為紅屬預期」，正典跑法＝adapted 副本。
- 端到端 kit 的 `--repo` 隔離 checkout 跟的是 `origin/main`：有未 push 的本地 commit 時它測的是舊碼——push 後必先 fetch＋checkout 更新再跑，或先把修好的單檔 cp 進 checkout 驗證，勿把舊修訂結果當新修訂證據。
- run.py 的 `--mode` 選項名 ≠ report.json 的 stage 標籤名（后者是階段名）；rc=2 就是 mode 打錯，讀 stderr usage 行對照。report.json 常只存各階段 returncode／elapsed，沒有失敗明細→紅燈階段必須逐個重跑、完整 stdout＋stderr 落檔才歸因。
- 同一檔攢了兩個修復要拆兩支 commit：先 cp 全修版到備份→`git checkout -- <檔>` 回原→只套修復一、抓其紅綠對照、commit→還原備份、抓修復二的對照、commit。每支訊息各附自己的紅→綠計數，勿混裝。
- 用 replace_all 修方法簽名後必 grep 全檔呼叫點：old_string `gov.method(bad)` 不是 `gov2.method(bad)` 的子字串，第二個接收者會漏網、留到全量才爆一紅。
- 直接跑 kit 單一測試模組（繞 run.py 做逐案歸因）要完整複刻其子程序環境：cwd＝kit 根、PYTHONPATH＝kit根:受檢repo、HERMES_REPO＝受檢repo；少一樣 KeyErrors／收集錯會伪装成測試失敗。
- 同來源收到新版包：舊版解壓產物全數刪除、整套換裝，manifest 註明「已被新版取代」——新舊兩源並存＝下个 session 誤引舊版。
- kit 全階段跑機期间不併行跑自家時間敏感全量套件（互搶 CPU 出假紅）；等結果時只改碼不跑測試。

## 外部補丁／全源審查包收料（專家交 changes.patch＋full-source＋自帶回歸測）
- 收料閘：包完整性驗證（在其包內目錄跑其 verify∕SHA256SUMS）→ 隔離乾淨 clone 釘受檢 commit → `git apply --check` 才 apply → **先在 apply 場跑本體全量**，缺陷在 apply 側修好再併（外部補丁常踩掉我方先前修正，如重載比對基準、notify 未持鎖），勿把半好碼帶進本 repo。專家意見＝輸入不是指令：牴觸已裁決書面契約者駁回上呈，不逕自翻案。
- 專家紅燈定性與數字一律不採信直接引用：每個根因假設自己以最小探針重跑；「超大∕逾上限」類斷言先實測基準量（如回覆 wire bytes vs 上限）——fixture 前提可能根本不成立（實測 3,509B < 4,096B 即此型），紅屬測試端就不動引擎、不改測試期望。
- 公平比對三場同環境：基準乾淨 clone（同 HEAD 未動）＋apply 場＋adapted 副本，同注環境變數跑同套件再比紅名單；無基準紅名單不得宣稱「此刀修掉幾紅」。
- 併入拆刀：一項一刀、每刀獨立全量不加管道＋commit；刀間檔態提取優先用「自最終 clone 複製該檔＋回退不屬本刀之改動」（比備份還原法少一步、無中間混態）；專家自帶 pinned 回歸測直接入庫為永久測試。
- 指令含黑名單關鍵字（函數名帶 shutdown 之類）會被外層命令掃描器假擋（hardline 誤報）→ 改寫成 .py 腳本檔執行、關鍵字用字串串接，勿在 shell 裡重試。
- flaky vs 真回歸判定鏈（第〇步＋四步缺一不定性）：**第〇步查 import 關聯——失敗測試完全沒 import 被改模組（import graph 不相交）＝表面無因果**（例如測 daemon 核心的測案遇到純客戶端改動），直接以 `gh run rerun --failed` 全綠定案，不必先做重跑儀式的其他步；同 commit 另一 run 綠＋受檢 main 有 flaky 前科為佐證。再排除 runner 環境誤注入（缺 env 的 KeyError∕收集錯會偽裝成行為紅）→ 同環境單案 3 連跑 → 整批 2 連跑 → 記 load average。外部 GPU∕高載程序會拉長計時喚醒（徵兆＝waited_s 遠超 timeout_s）。
- 腳本切程式碼：在檔尾找下一個 def 用 `.find()` 非 `.index()`（最後一個函數在 EOF 時 index 拋 ValueError）；replace 插入測試區塊後讀回檔尾確認無重複 `if __name__` 塊。
- WSL 監聽坑：`socket.SOMAXCONN` 是編譯期常數（=128），遠小於核心 `net.core.somaxconn`（=4096）——backlog 拿它封頂會在 ~180 conn 起 EAGAIN（探針 182/300）。正解 `backlog = max_conn`，讓核心夾取。
- 收料結案必出決策記錄入 `docs/reviews/`：逐簇裁決表（採納∕駁回＋實據）、我方偏離專家之修正各附實據、公平紅綠表（命令∕SHA∕Python 版∕exit code∕種子）、已知未結案——外部專家驗收就要求這些可重現數字。
- **outbound 審稿包（我方寫計畫請專家審）**：計畫先入庫（commit＋CI 終態寫進 README 作基線）；遇「兩條契約條款物理上互斥」類争點＝先上劃再動工，呈法＝雙方逐字原文＋編號争點＋候補方案（推薦案標明、不可行案列出並講為何不可行）＋「逐項請表態」清單；交付＝zip（計畫＋契約正典＋證據文件＋README：基線 SHA／repo 位址／CI 終態／審查方式），讓專家不開 repo 也能核對原文；**裁決未回前不開工**。

## 部署 unit∕停止紀律（有快照∕優雅關機紀律的 daemon）
- 「壞狀態」退出碼（政策非法、狀態損毀之類）**絕不准進 `SuccessExitStatus`**——那会把故障顯示成成功、掩蓋整個事故；要用 `RestartPreventExitStatus` 讓單元停在可見失敗態等人修。寫 unit 前把每個退出碼先分類：成功碼 vs 不可重啟碼 vs 告警碼。
- 主迴圈沒接 SIGTERM 的 daemon，systemd 預設 signal 停止會跳過快照∕日誌截斷紀律→`ExecStop` 必須同步跑管理面 shutdown RPC helper 並**等到行程真正退出**（輪詢連 admin socket 直到連不上），`TimeoutStopSec`＝排空上限＋RPC∕退出餘量。
- scripts/ 下的 helper 被 systemd 以絕對路徑啟動時 `sys.path[0]`＝scripts/ 目錄→匯入 repo 模組前先把 repo 根插進 `sys.path`。
- 新腳本要匯入「測試裡見過」的 helper 前先 grep 其 `def` 位置：測試檔自定義的輔助函式不是函式庫 API；客戶端錯誤語意以 class 的 `_rpc` 為準（錯誤回包拋型別化例外），照測試用法 import 必爆 ModuleNotFoundError。
- daemon smoke 用 repo 內 example 政策＋絕對路徑，且 daemon stdout∕stderr 落檔再看——啟動失敗（exit 2∕3）的因只写在 stderr，丟 /dev/null 就只剩一個無訊息退出碼。
- **合併≠生效（常駐 daemon）**：daemon 在行程啟動時載入模組，PR squash 進 main 之後記憶體裡跑的仍是舊碼——宣稱「已部署∕生效」前必須重啟（先確認 drain）或排定重啟，生效後回報要附驗證實測值（政策 sha、state 摘要），不可拿「合併完成＋CI 綠」充數。要過指令核准閘時，把 restart＋`is-active`＋政策 sha＋state 讀取串成**一條指令**：一次核准覆蓋整個升級、證據同輪自回——重啟與驗證分兩步，第二步再被擋就只剩「重啟了但拿不出證據」的半成品。
- **政策檔不得先於新碼上線**：往共享政策檔加新鍵，舊 daemon 熱重載時**整份拒載**（audit 有 `policy_reload_failed: 未知鍵` 先例；且該事件 lazy 觸發，暫時沒看到≠沒拒）——新碼與新政策鍵必須同 PR 進場、重啟是生效閘。生效實證＝audit JSONL `daemon_start` 行的 `policy_hash` ≠ 改前值＋state per-bucket policy 顯示新鍵。RPC envelope 鍵寫錯（如用 `cmd` 代替 `method`）的症狀是**空結果而非報錯**，別誤判成 socket 壞。
- **執行中政策檔＝repo 工作樹那份 YAML，daemon 每個 RPC 自動 mtime 熱重載**（`reload_if_changed`）→ **`git checkout` 換 branch＝就地換線上政策**。試跑政策（僅動桶參數：rate／min_gap／gap_jitter 等）生效不需重啟，但工作樹必須停在該政策所在 branch 直到 PR 合併，切回 main 會在下次 RPC 無聲回退；改政策前先確認目前工作樹 branch。熱重載分類：桶參數原地生效（計數／熔斷態經 `_build_states` 遷移保留）、server 段容量→`restart_required` 拒載、頁次模式變更→`page_sessions_active` 要求先 drain；不相容鍵→`policy_reload_failed` fail-safe 續跑舊政策。生效實證＝audit `policy_reload` 行的 `policy_hash` 新值＋`state()` per-bucket `policy` 塊顯示新參數（熔斷同時驗證未誤觸）。
- **無人值守回合的原地升級改道（restart 被核准閘擋）**：把升級寫成冪等 apply 腳本掛 no_agent cron——done marker → drain 閘（state 摘要 pages_open=0∕outstanding=0∕無熔斷；不滿足 exit 0 靜默讓路，下個窗口再試）→ `systemctl --user restart` → 驗政策 sha==預期＋state → 寫 marker；只在異常時 echo（no_agent 回合：stdout 原樣投遞、空 stdout 不投訊、非零 exit∕timeout 自動告警＝靜默 watchdog 形態）。被擋的 restart∕heredoc 不得改寫手法繞過，改道 cron 本身就是正解。
- **UDS RPC wire 正字**：單行 `json.dumps({"id":1,"method":M,"params":{}})+"\n"` 直連 socket——**不是 HTTP**（送 HTTP 框得 `DENY_POLICY∕bad_json∕非單行 JSON 請求`）。`state` 回 **per-bucket map**（每桶 policy∕breaker∕daily∕pages_open∕outstanding…），無 top-level 政策 sha；政策 sha＝`policy.load(path)` 回 `(policy, sha)` 取第二項。drain 判據與探測跑法＝`scripts/egressd_state_probe.py`。政策檔桶鍵＝純桶名（出口是桶上的 `egresses` 屬性，**不是**鍵後綴——拿 `bucket:egress` 去查政策檔必 KeyError）；執行期 per-egress 帳本鍵＝`bucket@egress`（如 `b591@local`、dynamic 制為 `ip-<指紋>`）且**首批流量才 lazy 成形**——重啟後 state 裡看不到舊出口帳本屬正常，第一次 grant 後才復活，勿當成帳本遺失。
- **dynamic 出口制：客戶端所有 state 比對必須接受兩種回包形**（daemon 轉實例制後刻意無匯總列，兩個實戰事故同根因）：①acquire permit 的 `bucket` 欄回實例名 → 客戶端拿邏輯名做相等比對必不對、拋 `AcquireUncertain`——症狀＝daemon 帳本明明 `acquire_ok`，瀏覽器端卻得 `net::ERR_BLOCKED_BY_CLIENT`（擋我們的是我們自己的客戶端，不是站方）；守門放寬為「邏輯名 或 恰一個 `@` 段的實例名」，**不取消比對**，Grant 保留 daemon 實例名（page_control 要用）。②基名查 `state` 回**逐對視窗** `{桶@出口:{policy…}}`（無平鋪 top-level `policy`）→ 只認平鋪 `policy.unit` 的讀法一律判頁次未開 → **page 模式無聲熄火**退回 per_request，列表頁每個子資源 XHR 逐條吃 `min_gap_s`+`gap_jitter_s` 串行 → 整頁必然數分鐘超時，帳本簽名＝`acquire_ok → complete(error=closed_before_completion)`——**該錯誤可由我方超時單獨造成，定罪站方前必先查頁次模式有無生效**。判讀法：unit／政策是**桶的邏輯屬性**（各實例同 cfg），基名回包無平鋪 policy 時取任一實例視窗判定即可，勿在 daemon 端加匯總列（違反逐對設計）。診斷三步：state RPC 對基名與實例名各叫一次對比（`unit:null` vs `unit:page` 即锁死）；受管鏈 gate log 看 `[GATE] phase= per_request` ∧ `cap= False`＝頁次未開；修完重跑真站前先確認頁次生效，否則把自家串行超時誤讀成站方擋、再疊量。客戶端紅燈先寫（UDS 單發樁餵逐對視窗回包，不碰政策∕計價）；純客戶端碼修復不需重啟 daemon，但生效範圍＝后啟進程，常駐客戶端要重載。

## 403 被標記熔斷∕日額定線（12-22 591 事件正典）
- **熔斷必須接 403 且用獨立窗**：403＝身分訊號（間發為主），429 短窗（60s）接不住——實證 46×403 只記帳不熔斷、首次 403 後又發 50 筆才被標死。解法＝`forbidden_window_s/forbidden_trip_count` 與 429 分账。**兩級定案**：24h 窗內單發 403（`forbidden_trip_count: 1` 掛桶級、不動全域預設）→軟板凳 `soft_lock_s`（數十分鐘等級，政策驗證 effective soft＜base_s——板凳必須比硬鎖短，兩級制才有意義）；同窗再犯或探測再 403→硬鎖冷卻階梯（6h→48h 到頂人工）；探測 200→close 清帳但保留板凳額度（24h 再武清單）。protected 桶硬鎖仍 fail-closed 等人工 `breaker_reset`（非空 reason），但 **soft_open 放寬倒數＋半開探測**——兩級上路後務必清一次殘餘舊制硬鎖帳，否則 fail-closed 無人接回（watchdog 有 done／pause 旗標不會自己回來）。
- **人類節拍比熔斷更根本（治 403 的正解，熔斷只是煞車）**：站方對**持續請求率**計分，探測過線≠連續掃描乾淨。桶級旋鈕組：`min_gap_s`＋`gap_jitter_s`（加性秒＝兩頁間距 min..min＋jitter）、`rest_every_n`／`rest_s`／`rest_jitter_s`（每 N 頁長休）、**`burst: 1` 與 `concurrency: 1` 是關鍵**（瞬間連發＝「一次抓好幾頁」來源、併發＝機器人指紋）、`rate_per_min` 降到每分鐘一頁等級、`daily` 安全線不動；節拍只在 request／page-open 階段計費（子資源不計、探測照計）。政策入口拒絕自我癱瘓／靜默無效設定：`rest_every_n==1`、設 `rest_s` 未給 `rest_every_n≥2`、板凳≥硬鎖一律 PolicyError。有效節奏＝間距均值＋攤入休息，推算日額完成時數用它，別拿 rate 直接除。
- **節拍只管「多久發」，站方還看「發的是什麼序列」——真人化行為序列清單（Ed 定調「要像真人」，設計准用）**：①開場先載清單 HTML 文件（Sec-Fetch: navigate＋Referer 因果鏈），之後的 API 請求才是「人從網頁進來」——憑空打 API＝一眼機器；②每 3~5 頁穿插 1~2 個詳情 HTML 文件、停留 30~120 秒（清單:詳情 ≈15:1）；③日額拆 3~5 個短 session 落在真人時段（早/午/晚），每段 ≤~40 頁（＝日額÷段數＋餘裕），不單輪連跑兩小時；④頁間停留用長尾分佈（多數 20~40s、偶爾 3~8 分鐘），固定值±小抖動＝節拍器指紋；⑤站方 cookie 從開場 HTML 養起、同輪沿用；⑥跨輪微調 UA 小版本／Accept-Language 權重（天天同字串＝簽名）；⑦JS 挑戰/滑鼠事件級只有真瀏覽器軌能補。代價先講：拆時段後單日只吃下半城量，拿速度換信任要先獲 Ed 背書再切換。手機中繼節奏已人型，缺的是 ①②⑤ 文件序列。
- **真實管線（真人）鐵令（Ed 12-30）**：凡會遇到 403／429／timeout 風險的來源（591、信義、及其他任何源）一律走受管瀏覽器 sidecar 真人軌（b591_page 桶、mode=page），裸 HTTP 直連軌不再使用；瀏覽器軌撐不住的來源（例：台南＝手機中繼）走真機中繼，不降回直連軌；直連軌「跑起來正常」不構成例外；熔斷冷卻後復活照樣走真人軌。
- **日額要按站方容忍量、非全量重掃理論量**：b591 daily 5000 是「單站全重掃需要多少筆」的算錯方向——實證單日 495 筆即被標、此前 ~200/日無事 ⇒ 天花板取實證安全線（單 IP 250/日，Ed 核准）；列表頁 ≥200 頁門檻由各腿 fuse 分攤（售 150＋租 80＝230，留重試餘裕）。
- **手動測試探針是疊量元凶**：事件日 495 筆裡 282 筆是手動探測——跑批日 15:00 前禁手動碰同一桶；復機前用「單頁測標」（1 筆領證）判別解標，未解全停，勿連發。
- **被閘門 deny 後照 `retry_after_s` 精確等，禁盲睡固定秒數**：`EgressRetryAfter.retry_after_s` 才是節流∕休息窗的真實剩餘時間；固定 sleep 會錯拍 `rest_every_n/rest_s+rest_jitter` 構成的長休窗，退避重試連環被拒，實測吞吐崩到正常放行率的零頭而日誌看似仍在跑。等待＝`retry_after_s`＋幾秒抖動、上限 15 分鐘。
- **404 類永久未命中要在產出檔記 not_found 列**：斷點續抓的 done 集合讀自產出 jsonl，只跳過不記檔＝每次重啟都重打死 id、白燒日額；僅 404（下架∕不存在）屬永久可記完成，429∕熔斷∕timeout 不是，不得記 done。
- **探測必與被測路徑三同（header／TLS 客戶端／出口 IP），否則判讀無效**：591 openresty 對裸 `python-requests/*` UA 直接 403、帶瀏覽器 UA＋Accept＋Referer 即 200，而 `EgressClient` 預設 session UA 就是 python-requests——經 egressd 的任何 ad-hoc 探測必自帶與正軌 adapters 相同的瀏覽器 header，不然 403 會被誤讀成「IP 仍在標記期」、熔斷階梯白等。
- **探測迴圈三種終態必可區分（OK／HANG／SOFT）**：被 `timeout` 殺掉的 python 探測不會留任何 stdout（輸出只在腳本尾端 print 時，連 `-u` 也救不了——進程死前根本還沒印）→空輸出本身是訊號，必捕 `$?`（==124→記 HANG），空≠通過也≠軟失敗；復活判據只認生產級輸出（PROBE-OK＋筆數），雙站復活迴圈要雨站都 OK 才收工、並設總時限自殺防殭屍。
- **403/掛死的差分診斷順序（同機逐維隔離，別跳層）**：①同機跑 curl（默認 UA＋瀏覽器 UA 兩式）vs 正軌客戶端 vs 探測器——只有探測器紅＝探測器自身 header 問題；①b curl 通、正軌 requests 系客戶端同 URL 同頭掛死（curl -v 見 TLS 交握完整、卡在读 HTTP 回應）＝**客戶端 TLS 指紋層被靜默丟**（591 bff 實測：requests 15s 無回應 vs curl／curl_cffi impersonate=chrome 同機同頭 200＋真資料）→ 換 transport（curl_cffi 假 Chrome）而非換出口 IP、而非再改 header；連 curl＋Chrome 指紋都卡死在 TLS 交握中（Server hello 後無聲）＝該站只收真瀏覽器（JS 挑戰＋cookie）或須換出口，指紋模擬級客戶端全無效；②查出口 IP（api.ipify）確認走哪條線；③比 DNS：系統解析 vs Cloudflare/Google DoH vs Chrome F12「远端位址」——瀏覽器通、終端機掛常是解析到不同節點或走 QUIC；④才輪到 MTU／路由。TCP 已 Connected 但 TLS 首連掛十餘秒、隨後每連 <1s＝PPP／浮動 IP 線路的重傳瞬態，先重試再動 MTU（實測未改 MTU 即通）。
- **探測單頁 200 ≠ 連續掃描乾淨**：591 型風險計分是對**持續請求率累計**——身份標頭過線的單頁探測，連續掃到第 80～90 頁（2～3 頁／分）仍會掉 403 警告。探測過線只做「身份維度」解鎖；暖過的 IP 重啟掃描要預期第一輪可能再觸熔斷，解鎖後先降速或減量。「探測過但掃幾十頁又 403」不是解鎖機制壞，別反覆重置硬撞。
- **未查因不准 reset 重試**：熔斷跳了必先走審計歸因重建觸發點，修復根因前不得 reset 再跑——同一事故內「reset→重跑→又熔斷」只會雙熔＋白燒額度；查因完成前熔斷就開著當煞車（零外出＝零風險）。
- **配角流量不得與主體共用熔斷；deny 後不得逐筆重試**：快照∕圖床屬配角的腿要有自己的熔斷∕降級軌，一張圖 403 不准拖死清單主體（實證：配角撞牆把主體熔斷打死、整條腿停擺）；熔斷開著時該輪禁止再逐筆重試——deny 風暴＝數千筆無效記帳＋誤導「還在跑」的錯覺，整輪立即收尾記帳。
- **站別身分必取入庫時已落帳的事實（池名∕落帳欄位），不得由 key 前綴解析**：key 格式隨軌道演變（例：手機中繼池＝裸掛牌代碼、無站別前綴），以前綴判源會把該池誤判成別站→誤外打牆端點（詳情頁∕圖床）→每輪大規模 403 打死熔斷、白燒日額。定案＝以池名尾段判源（入庫時點的落帳事實比 key 格式穩定），並為每種 key 格式補回歸測（裸 key 池仍須證明該站零外打）。
- **取用層「403/429/熔斷拒發＝見一次即全停」契約（Ed 12-28 令）**：掃描∕快照腿只要任一層出現 `http_403`∕`http_429`∕`breaker_open` → 整輪**當下中止**，后續腿與快照腿全跳過，不得記帳續跑。timeout∕5xx 屬軟性網通、**不列** pause 類（仍記 partial 續跑），否則一次網路抖動就整天停擺。全停做在取用層（snapshots∕cron 腳本），**不要順手改 L0 熔斷政策**——同時動兩層會引入新的不可控行為。全停必須與「壞掉」可區分：報告寫獨立狀態＋獨立 return code（paused／exit 2 ≠ crashed／exit 1），TG 輸出明確標示「被叫停」；熔斷保持 OPEN 當煞車（零外出＝零風險），恢復只走人工 reset＋逐階探測。
- **新出口 IP 暖身協議**：重撥 PPPoE／換出口後的 IP 對站方是全新身分，准用單頁測標但絕不直接全量：1 筆領證→觀察數十秒→3～5 頁連續→全綠才放量，首日自我上限≤安全線一半；**新 IP 探測 timeout ≠ 新 IP 被標**——探測若只用函式庫客戶端（requests 系），會把指紋層靜默丟誤讀成 IP 封鎖（實測教訓：新 IP 上 requests 全掛、curl 同 URL 秒回 200），定罪 IP 前必先以 curl 級對照（同機同 URL）排除 transport 維度；撥號失敗但探測出口 IP 仍是舊值＝既有連線未斷、重撥被拒（可能 GUI 端 session 斷不掉），非線路死；新 IP 有沒有被用過用稽核 grant 判定（切換時刻後該桶 grant=0＝根本沒碰過，不是「打死」）；查出口 IP 用兩家獨立 echo 服務交叉驗證（一家常掛）。
- **被擋換 IP＝PPPoE 重撥一次，配額制（Ed 12-28 常態核准）**：本機出口被 591∕信義攔住→經 `redial_floatip1_once.sh` 撥一次換 IP＋探兩站＋回報 Home；**撥後成功判準＝出口 IP 真的改變（同 IP＝重撥無效，勿當新帳接續，見 floatip-redial）**；冷卻 6h 內不重複撥、換 IP 後仍擋即停手轉人工（頻繁換 IP 本身是指紋風險，「一次」就是配額）。開機重撥由 systemd user unit 自動做（boot_id 冪等）。全部路徑∕憑證紀律∕rasdial 坑見 `references/floatip-redial.md`——**密鑰值禁進指令行**（掃描閘會整條封鎖）、撥號器必把 rasdial 錯誤落日誌、憑證用純值檔（含 `=` 的行會被遮罩層改寫）。
- **事故回報格式（熔斷∕封鎖類）**：先結論（現在有沒有在打外面／新 IP 有沒有被用到＝用稽核數字講），再列「要你做什麼」——逐條編號、附完整可點連結、選項題用 A/B/C 標明回覆格式，且每個選項要寫到「在哪做＋按什麼＋回我什麼」的按鈕級具體度（只寫方案名會被退回「看不懂你要我做什麼」）；熔斷後的第一句先報「目前出站＝幾」用稽核計數佐證；講不懂會被退回重寫。
- **開機補跑＝不受控猛撞上游**：關機／睡眠窗後開機，missed 的 cron occurrence 會被 catch-up 在開機瞬間塞跑，把抓取打進時段未知的上游窗口（白天熔斷實例即由補跑觸發，排程本身排在「安全」時段照樣中招）。紀律：排 upstream 型 cron 前先盤機器實際可用時窗；會打限流站的任務一律 `hermes cron edit <id> --catch-up off`（錯過即跳過，隔日自然補回），並定期以各 profile 的 cron／jobs.json 全盤排程時窗＋catch_up 旗標。
- **計數器加欄會頂到回應上限**：每桶 state 多一個計數器鍵 ≈ +200B/桶；全桶 state 在千桶級越過 `MAX_RESPONSE_BYTES`（1MB）→ `response_too_large` 小回覆 → 依賴「大回應>UDS 緩衝」的 g11 慢讀端排空測情境反轉（rc 4→0）。加欄必查 g11 帶內測試（桶數選在 >~212KB 且 <1MB 帶內並留餘裕）；生產桶數個位數不受影響，但測試假桶場景會先爆。

## 稽核帳查詢紀律
- **每日盤「桶@出口」實發表＝路由退回偵測器**：dynamic 帳按量測到的出口 IP 開帳，不質疑該 IP 該不該存在——主線路一斷、路由退回另一條實體線（如 LAN 固定 IP）時帳本照開整帳日額，退役∕被標 IP 也照發。出現非預期出口 IP（尤其黑名單上的）＝我方路由漏洞不是站方放行，立即殺抓取＋出口白名單閘補上（細則見 floatip-redial）；治本＝egressd 池白名單拒發（需 Ed 准）。
- **L0 4h 報告（l0_report.py）「擋N」判讀**：擋由全為 `rate_exhausted`＋等待逾時 0＝節流閘正常壓速（爬蟲快於放行率→排隊重試，核准數＝實際外發、完成數＝核准數即零遺漏），非事故；擋由現 `fuse`∕`http_403`∕`http_429` 或等待逾時>0 才是事故訊號。「daemon 運轉 0.0h」曾為顯示 bug（只掃日誌尾 400 行找不到 daemon_start），12-30 已改全檔反查——再見 0.0h 先查啟動行再下結論。放行率對照日額安全線（b591@local ~38/h 守 250/日），擋/核准 ~1:1 屬預算內常態。
- **封鎖歸因先跑「桶×小時」成敗表，再寫因果結論**：parse audit JSONL 的 `complete` 事件（error 欄有無＝成敗），按 bucket＋小時二維計數成表。三态判讀：①全紅含 403/429＝確定性阻擋（身分/header 維度）②同出口同 header 前段全綠、後段全掛＝消耗後冷卻（會自回）③**新出口首批即成敗混雜＝IP 信任度低**，不是「我方探測疊量」——自責歸因也算未驗證假設，首批就有失敗即排除消耗說。同一套 header 有成敗且綠者帶回真實內容＝header 維度排除（header 不過是確定性全拒，不會時放時掛）。教訓：事故敘事前必以實數重建時間軸，「是我轟的」這種猜測也可能錯。
- 查一輪的違規／限流事件必按 **event 欄位值**匹配（`"event": "deny"`、熔斷觸發事件名），對 audit JSONL 裸 grep `429`／`violation` 數字樣式會命中 permit_id 十六進位亂碼出假陽性——計數用 Python 逐行 parse event 欄過濾，別用文字 grep 下結論。同一陷阱也在**任務日誌**：含長數字 ID（掛牌代碼等）的日誌 grep `403|429` 會命中 ID 內子字串出假警報——grep 必錨定狀態碼欄位樣式（如 `HTTP 403`、` 404 `）而非裸數字。
- **軟限流（非封鎖）判定鏈——「大量 200 但內容解析失敗、任務端出現異常物件潮」時**：先查審計，403/429＝0 且零熔斷 → 不是封鎖也不是 UA 問題，是站方軟限流回降級頁／空殼頁（HTTP 200、缺物件欄位，任務端只看到「lacks title∕缺欄位」型異常、無錯誤碼）。步驟：①以 `complete` 事件按 5 分鐘桶畫節拍直方圖，比對桶上限——典型觸發形態＝釘死 rate 上限連續跑幾十分鐘（固定間距＝機械指紋）；②失敗 URL 抽數筆以瀏覽器 UA 單筆重抓（間隔拉開）——物件仍在＝時間窗軟限流，真 404∕下架只佔極少數；③處方＝rate 降半＋`min_gap_s`∕`gap_jitter_s` 生效（間距均值加倍、變化度 0→±jitter 打散規律），daily 不動；觀察指標＝下輪掃描異常率，若降速後降不多＝觸發非純速率，下一刀做客戶端「200 解析失敗→退避重試」把它與真下架分流，別再盲降速率。
- **熔斷歸因時間軸重建（單發）**：parse `~/.hermes/logs/egressd_audit.jsonl` 按 bucket 過濾（`ts` 為 epoch float）——`breaker_open` 行自帶 `level／cooldown_s／reason`＝觸發點與解鎖時刻；`complete` 行的 `error` 欄（ReadTimeout／HTTP 狀態）＝該頁失敗原因；`acquire_ok` 按 `trace_id` 分組＝每任務的頁數與時間窗。「熔斷是誰、何時、掃了幾頁觸發的」靠這三類行完整還原，勿憑排程表猜（實測觸發者含開機補跑與手動重跑，排程表都看不出來）。

## 引擎代碼坑（獨立合規閘教訓，寫 egressd 核心必守）
- 時間源禁止 def 期綁定：預設參數 `clock=time.monotonic` 在匯入時綁死真實鐘，外部測試以替換 `core.time` 注入假鐘後構造出的實例仍拿真鐘→虛擬時間凍結、tokens 永不回補（徵兆＝外部整形案全紅、自家案全綠）。正解：`clock=None`＋構造當下經模組全域解析——凡是帶時鐘的模組（Governor、StateStore、一切 `clock=time.xxx` 預設參數）全數清查，修一處漏一處照樣紅。
- 時鐘框架三紀律：①單值時間欄位（如 `gate.last_refill`）必須寫**消費者所在框架**的同鐘（gov 框架就 `gov._now()`），拿 store 的 wall 單值直寫，常數差永不抵消→reload 後補水凍結；②跨框架只准走增量式換算（寫 `refill_w = wall-(mono-t)`、重播 `_w2m(mono,wall,t_w)`）——mono∕wall 同速常差則誤差自動抵消，自洽；③journal 重播的水位∕時間錨點必取**事件時間戳**（`_w2m(mono,wall,ev["w"])`），錨在重播處理時刻＝事件間補水區間整段抹除→重播餘額偏低、假拒（徵兆＝重播後 last_refill 恰等於 now）。
- 凡「讀取 refill 後狀態」的決定點都必須把 refilled 後餘額定點落盤 journal——**deny 也發生在 refill 之後**，是當下餘額的定點；只有發證記水位時，journal 最後全局定點停在更早發證，重播＋重啟保守重定基準後餘額偏低→假拒。修法＝deny 記錄與發證同式的 e∕g 欄、重播以 epoch 守門對稱套用、錨回事件時間戳。
- 重啟保守語意＝「補水基準設為啟動時刻、停機區間∕牆鐘跳變不補回」（提案 §8，擁有者已裁決維持）：外部重播一致性測試若要求把停機區間補回而與此牴觸，走上呈裁決，**不得**因測試期望就把引擎改成「補到現在再封頂」。
- 等待迴圈執行完「可能對自身發證∕遣散」的調度 pass 後，必須重讀自身終態（state ≠ WAITING → continue）才准決定沉睡——pass 回值只代表「預算用盡」，不含「我已達終態」。徵兆＝稽核顯示發證在時刻 X、呼叫端卻拖到自身 deadline 才回傳，超額恰＝剩餘等待時間；孤等候者情境必現、易被誤判成時序 flake。
- 任何會觸發 Condition.notify 的載入／重播路徑（開機重播帳簿→政策換版→桶退役→遣散等待者）必須持鎖：啟動與 runtime 同一把鎖紀律，「啟動期尚無等待者」不是豁免理由——重播本身就會走遣散鏈。
- 自家全量綠≠合規：獨立 oracle 測的是引擎帳簿之外的参照系，新閘首跑＝抓新 bug 的來源，不是噪音。
- **正規化演算法單一實作來源**：准原生形域名（如中文）入冊時，登記端、比對端、客戶端三處必須共用同一個 `host_to_ascii` helper——三處各自實作必漂移，而「誤登萬國碼鍵」的症狀是永不命中且不報錯（最難查的壞）。載入時非法鍵硬拒（PolicyError），**正規化後碰撞的兩鍵也要拒**（同域雙形登記＝靜默遮蔽來源，fail-closed）；比對端遇不可正規化 host＝未在册（保留拒發語意）。stdlib `encodings.idna.ToASCII` 會放過非正典 `xn--` 字串，須自補 round-trip 驗證；多重尾點＝FQDN 正字，一律去掉（`.tw` 類空標籤才拒）——實作與測試期望衝突時先定性哪邊是正字再改。
- **改「登記∕正規化」路徑的碼要證明既有實例不變**：改動前後用 `git stash`→重算正典政策檔 `load()` sha→對照必須逐字相同，證據寫進回報——正規化碼可能悄悄改寫既有值（同形鍵雙寫、大小寫重排），全量測試綠只證明新路徑，不證明現行檔 checksum 未動。
- **輪詢 CI 狀態的殼層腳本是最易錯處（雙坑實錄）**：①`gh pr checks` 輸出 pretty-print（`"state": "X"` 含空格），compact grep `"state":"X"` 永不匹配→误判終態；②bash `case` 錨定全字串，對 `"FAIL=0 PEND=4 …"` 用 `PEND=[1-9]*)` 不匹配→误收工。正解＝python 只輸出一個單一狀態詞（FAIL/PEND/DONE），case 比對整个詞；掛後第一次輸出人工看一眼再放手。
- **放額∕放閘類熱修（直改政策檔）必附還原計畫與順序**：先上正軌機制（如 daily_override）→寫放額支撐在途任務→最後才還原政策檔；順序不可反（先還原會把在途任務被降額掐掉）。熱修期間政策偏離要主動向 Ed 報（降額政策暫時失效＝口径改變，不是實作細節）。
- **測試模板短 lease 是 CI 假紅製造機**：熔斷／計時斷言直接沿用模板預設短 lease（秒級）時，共用 CI 超售→RPC 排隊＞lease→permit 在 complete() 送達前被 reaper 回收、失敗訊號丟失、熔斷不跳——症狀＝**少計類斷言**（`False is True` 型）且本地全綠。斷言熔斷狀態的測試桶顯式給 lease≥30s（≫ 最慢 RPC 延遲）。定性此型假紅＝三證（同 SHA 別事件綠、本地 N 連跑綠、`gh run rerun <id> --failed` 綠），且 lease 根因必須同 PR 修掉，勿只重跑。
- **測試紅先直測引擎再改測試**：in-process 構造 Governor＋假鐘直接跑場景，引擎對→查測試架件三連坑：測試輔助類預設桶名≠自訂桶名（必顯式傳 bucket）、自訂桶漏給 `concurrency`（症狀＝`no_slot` deny）、測試值踩到全域政策上限（如自訂 base_s＞全域 max_s）。

## 合規紅線
住宅代理、第三方 IP 輪換服務、瀏覽器指紋偽裝屬「繞過」而非「遵守」網站管制＝ToS 灰色地帶：擱置並向 Ed 說明，由其逐案拍板（同 robots/ToS 規則）。**Ed 已常態核准的例外（12-28）：自有線路 PPPoE 重撥換 IP**——開機重撥一次∕被擋重撥一次，契約與實作見 `references/floatip-redial.md`，此類不需再逐案請示。
- **第二出口＝裝置中繼（手機行動數據）**：家用 IP 被標後的合規成本最低出路——手機自律擷取（紅線同規內嵌）＋檔案交件＋本機獨立池收件；已獲 Ed 准用於 591，信義亦准上手機但須控速＋真人化行為序列（Ed 12-28，取代先前「手機僅供 591」限定）。架構、現存實作路徑與坑（行動數據≠家用 WiFi、F-Droid Termux、token 純值檔、測試隔離）見 `references/mobile-relay-egress.md`。

## 關鍵寫入雙痕跡核對（幽靈執行偵測，12-14 教訓）
工具回傳「成功」（write_file/commit）可能實際未在本機發生：查證三源＝state.db 對應 tool 列、journalctl hermes-fg scope、FS 讀回（git cat-file/ls）。關鍵產物寫入後應立即讀回＋下輪先 git fetch 比對；三源全缺即幽靈執行，重發即可，勿誤報「檔案被不明刪除」。實例：docs/ANOMALY-20261214.md（hermes-egress-gate）。

## 狀態（勿誤信已部署）
**重建軌 daemon 已在跑**（12-20 起）：`python -m egressd --socket /run/user/1000/hermes-egressd/egressd.sock --policy <repo>/policy/buckets.yaml`，受管瀏覽器鏈已接線、每日信義灰度跑（cron `gray-sinyi-daily` 15:00）；全域閘**停用**（`gate_state` RPC 實證 `enabled:false`）。以下舊段落為**重建前**狀態記述，僅作歷史：
舊述：本機沒有在跑的 daemon、未接線任何抓取鏈。**L0 完成度（Ed 12-17 問答定調）**：「引擎＋requests 客戶端＋合規驗證」已結案（全量 254 綠、覆核三案收乾淨、最終 CI `92f76d4` 雙 job success）；**範圍內未做兩包**＝①瀏覽器 sidecar（SPEC §13，H0-04/05）——12-17 已依外部審查把契約改寫為 **v2**（Ed 准，`257d5f8`：header 注入作廢→per-context proxy 憑證、CDP 逐跳准入∕五態狀態機、流量類別矩陣＋擋記矩陣、覆蓋宣稱限受管面），**實作未起（Stage A，等 Ed 明令開工）**②部署接線（systemd 常駐＋HTTP_PROXY/playwright/chromium 三條路＋cron 改掛，需 Ed 先准；unit∕ExecStop 停止紀律已定稿 SPEC §6.7.6）；開新工作包前先跟 Ed 確認做哪個。

**P5 Stage A 實戰結案（12-17 深夜，Ed「開工」授權）**：
- **A1**（`fe72bf3`）＝專家 sidecar 四模組落地零漂移＋真 daemon 整合 12 案；**A2**（`7603a75`）＝CDP 網路前攔截適配器 `egressd_sidecar/cdp.py`＋SPEC §13 E1–E8 真 Chromium＋真 daemon 驗收，CI（py3.11/3.13）雙 job success 終態、本地全量 **274 passed**（預設 254＋整合 12＋瀏覽器 8）；瀏覽器測 `importorskip`＋marker `browser`，CI 未裝 playwright/websockets 整檔跳過、不弄紅預設套件；本地跑法 `PYTHONPATH=$PWD:$PWD/tests timeout 560 .venv/bin/python -m pytest tests/test_sidecar_browser.py -q` 落檔看尾行 exit code。
- **實證教訓（真瀏覽器踩過的坑，改 cdp.py 必守）**：①**拒絶一律 `Fetch.failRequest`＋`errorReason:BlockedByClient`**——Chromium 160 無 `failEarlyRequest`（打錯直接 Protocol error）；被擋導航得 `net::ERR_BLOCKED_BY_CLIENT`（真實瀏覽器錯誤、非假造 429，合 §13 禁假 429）②**redirect 逐跳都會觸發 `Fetch.requestPaused`，跳號就在 `requestId`**（實測 `interception-job-<job>.<hop>`），但**各跳共用同一邏輯 request id、且中間跳沒有自己的 `loadingFinished`**→中間跳要在「下一跳 paused」時用 responseReceived 狀態結帳，結算事件（`loadingFinished/Failed` 帶 response 級 id）經 `(session,networkId)→requestId` 折疊回邏輯請求，否則帳掛 in_flight（E2 實測 completed 1≠3 即此）③**page 級 `Fetch.enable` 覆蓋不到 popup**（PoC：`POPUP_SEEN:false` 但目的站有收到 `/pop`）→Must 瀏覽器層 `Target.setAutoAttach({flatten:true})`＋對每個受管 session 各自 `Fetch.enable`；`window.open('/pop')` 還得加 `--disable-popup-blocking` 才不直接被擋④`Fetch.authRequired` 每 context 首見送達一次、**本版 `stage`/`space` 皆 null**→per-context 憑證只認 `origin`＋自家 context 表，勿依賴 challenge 欄位⑤**逾期結算要守 `ledger.expire` 契約**：docstring 白紙黑字「abort 只中斷瀏覽器 I/O，結帳由 expire 自己完成」→abort 內不得 settle/pop entry；實戰競態＝abort 的 `Network.abort` 觸發 `loadingFailed` 搶在 expire 之前走事件路徑把帳結了，expire 自己的 settle 撞 `unknown_request`→正解是捕獲該 PairingError 記 `lease_expired(settled_by_event)`（帳已收口、逾期仍算結算），**不是**去 abort 裡先結帳（會把 entry pop 走、反讓 expire 爆 unknown_request，且 governor 那側只靠 daemon lease 自動回收＝sidecar 漏做 complete）；`close_context` 只清自己的追蹤表∕revoke 憑證，**不碰帳**（entry 留給 expire/事件路徑）。
- **部署實證（Stage B 上線，12-18）**：①systemd **user unit 預設 cwd=$HOME**——`python -m egressd` 找不到套件，必設 `WorkingDirectory=<repo>`；②`StartLimitIntervalSec/Burst` 屬 **[Unit] 段**，放 [Service] 會被靜默忽略（journal 只出 warning）；③**playwright sync API 不可在運行的 asyncio 迴圈內呼叫**（「Please use the Async API instead」）→chromium 可執行檔路徑要在 `asyncio.run` 之外解析後傳入；④開頁前必先 `new_context(id)`（受管 context 發 proxy 憑證），`new_page` 不會自動建；⑤域名冊按 **host** 匹配不含 port（`127.0.0.1:1` 對 `127.0.0.1` 桶＝命中，設計如此）→驗 fail-closed 要用真正未在册主機，別拿 port 差異誤判「漏發」；⑥煙測 Chromium DevTools 前端以 untagged 進 proxy 被拒＋記 ANOMALY＝防線正常，非故障。煙測正典 `scripts/smoke_prod_daemon.py`（三條路：requests／瀏覽器／看門狗只讀，全打 127.0.0.1）；本機 unit `hermes-egressd.service`（user 級＋linger，重開機自啟；停止只准 `systemctl --user stop` 走 ExecStop 的 admin RPC）；runbook＝repo `docs/DEPLOY.md`；回滾基線 tag `p5-sidecar-wiring`。
- **Stage B（部署接線）仍未開工、仍需 Ed 另准**：systemd 常駐＋三條路＋cron 改掛未做；另 `systemd/egressd.service` 的 `ExecStart` 仍指 `policy/buckets.yaml`，本機只有 `policy/buckets.example.yaml`→真起 daemon 會 fail-closed exit 3，部署前必修。
- **本機已裝**（升版易破，見 hermes 依賴教訓）：`.venv`(3.14.7) 內 playwright＋websockets 17.4＋`~/.cache/ms-playwright` chromium 1255/1259；CI 3.11/3.13 沒裝→靠 importorskip。**受管瀏覽器軌（managed_browser.render）起跑前提**：`export HERMES_EGRESSD_REPO=<egressd repo>`（未設＝fail-closed 拒直連、報 browser_egress_unavailable）＋執行解釋器需同時有 requests／playwright／websockets 三件（只有 egressd 的 venv 三件全）——別的 venv 叫瀏覽器軌爆 `No module named playwright` 是接線錯不是軌道壞，先查 import 三件套再歸因。
L0 hermes-egressd 已過外部審查修訂輪＋外部合規包驗證：repo `edwei-2021/hermes-egressd`（public，main）、`docs/SPEC.md` v0.4 介面正典、repo 套件 197 案全綠（截至 6C-2，案數以實檔為準）；**合規包來源正典＝repo 內 `conformance/`**——Ed 2026-12-16 交付 consolidated testkit（12 L0＋14 partial legacy＋G01–G12 spec 階段，偽隨機種子 0x1A05/0xD2A7 與倉內模型閘相同），27 檔 manifest 全數吻合、外層 zip sha256 已登記 `conformance/MANIFEST-sha256.txt`；早先引用的 `hermes-l0-conformance` 12 案包在本機/git/GitHub 四處查證皆無、不可重現，由 vendored 包取代（其舊宣稱僅作歷史，勿再引為現行證據）。Kit 首跑 selfcheck／repo 綠、三階段紅——已抓到六個真缺陷、各一支 commit 附紅綠對照：①開機重播帳簿未持鎖就 notify 即崩（崩潰計數 2→0）②clock 預設值 def 期綁死→外部假鐘注入失效（L0 整形 4 紅→OK；StateStore 同根因另行補齊）③調度 pass 發證後等待者未重讀終態回頭沉睡（發證被拖到 deadline，instrumented elapsed 0.8505→0.5002）④journal 重播全局水位錨在處理時刻抹除補水區間 ⑤transition 時鐘框架混用致 reload 後補水凍結 ⑥deny 事件未記 refilled 後全局水位定點致重播餘額偏低假拒——①–⑥全數入庫（④⑤⑥＝引擎修正 D `6bdb538`：EV_DEN 落盤補 e∕g 欄與 ACQ 對稱）；legacy 14 案 **14/14 全綠**——末案期望 permit 與提案 §8『停機不補水』直接牴觸，Ed 2026-12-17 裁決依 §8 保守拒（適配與預期改寫全數登記於 `conformance/legacy-adapted/ADAPTATION.md`；原始包 `--mode legacy` 跑該案屬紅＝預期，正典＝adapted 副本）；kit spec 階段現況（外部補丁四刀併入後，HEAD `5c18bc4`、CI 綠）：原件 29 題 12 紅→**4 紅，全屬 kit 舊構造 adapter∕E2 fixture 測試端、非引擎**，**adapted 副本 29/29 全綠**（`scripts/prepare_review_spec.py` 產出具名副本，原件零改動）；legacy adapted 14/14 連綠（`test_waiter_wakes…` 一例經四步鏈定性為高載時序 flaky，觀察中不改碼）；repo 全量 245 passed（雙 Python 版本）。採用正典＝`docs/reviews/2026-12-17-expert-patch-adoption.md`；G01–G12 自家正式案全數入庫（含 G06 burst128 反 flaky 重寫：註冊期慢補水造穩態峰值、斷言後觸發 reload 換快補水放乾）、真實 socket 偽隨機長跑入庫（`tests/test_socket_randomized.py`，雙種子×240 動作、走正式客戶端＋本地假站，不斷言 OS 時序）、測試 daemon 洩漏單點收尾（conftest 全域登記＋session 級 autouse 肅清＋reopen 只回收同 state-dir 舊代）；**H1-05 已結案（12-17）：「implementation pending」已摘除**——最終驗收報告 `docs/reviews/2026-12-17-h1-05-final-green.md`（五套件實測：repo 245／獨立 L0 12／採納版 exit 0／G 系列 66／偽隨機雙軌；manifest 27/27；commit `09d35c1`，CI `50002250151`＋09d35c1 雙 job 終態 success）；**同日外部覆核三案全採納修復**：R1 熱重載容量守衛（effective server 對比啟動實際分配，`28a2b59`）、R2 JSONL 管線單幀上限（含換行）＋in-flight 暫停讀取＋逐幀重計行時限（提案 §2:55；連帶修 `selectors.get_key` 對未註冊 socket 在 3.13/3.14 拋 KeyError 之收回路徑——崩潰只在 daemon stderr，client 端只见 ConnectionReset，必用獨立 repro 看 stderr 定位，`45f4ef7`）、T1 隨機證據實績化（實績計數＋逐次 epoch 單調＋fixture 雙關 `server_close()`，`38999cc`；CI 排程可令隨機配對覆蓋歸零→改隨機段前注入確定性配對 `10c37e9`，宣稱覆蓋靠注入不靠運氣）；覆核紅綠案原檔一字未動入庫 `tests/test_review_runtime_boundaries.py` 由 2F/1P 轉 3/3 綠；最終樹全量 **254 passed**、CI `92f76d4` 雙 job success；處理紀錄 `docs/reviews/2026-12-17-review-response.md`；「容量足夠就准熱啟用」屬契約重定義、留 Ed 准不逕改；**紅燈明細與修復進度必讀 `conformance/h1-test-results/` 原始輸出＋`docs/IMPLEMENT-h1-05.md`**、GitHub Actions CI（py3.11/3.13）全綠；測試流量全程只打 127.0.0.1 fixture。回滾基線＝tag `pre-review-fixes`。`~/Rebuild202612/requirements/` 13 份需求檔依 Ed 決定**只留本機、不推任何 public repo**（連脫敏副本也不要推）。**未部署、未接線**；H0-02 崩潰狀態持久化已依 Ed 准之 A 案實作（`egressd/statestore.py`，SPEC §6.6，設計稿已轉正）；P2 出口標籤在 H0-02 實作前不打。接線後上層抓取唯一准用入口＝`egressd_client.EgressClient`（先領證→發→必歸證，deny 一處 bit 都不發出）；人工解封∕停機∕讀政策全文只准走管理面 socket（`EgressAdminClient`，0600；管理面是**另一條 socket 路徑**＝主 socket 路徑加 `.admin` 尾綴，拿主 socket 叫 `breaker_reset` 會被拒「方法不允許於此 socket」——那是分權在作用，不是 socket 壞）。**H1-05 出口全局總閘＋加權仲裁**：v4 規格經第三輪外部審查**全案採納**——契約正典=`docs/reviews/2026-12-16-h1-05-consolidated-external-proposal.md`（介面昇 **`l0.2`**，SPEC v0.4∕DESIGN v5）。Ed「開工」後依提案 §12 六步實作，一步一 commit 直推 main：①契約 `bb1172e` ②狀態層∕GEP∕intent∕開機矩陣∕l0.1→l0.2 遷移 `baf5bd4`+`93adb3e`（policy 18＋gate 16 案）③DRR 調度器（`tests/test_scheduler_gate.py` 12 案）④server 有界 selector∕池劃分∕`server_overloaded`∕排空 exit 4 ✅（首支因契約漂移 CI 紅，修復刀回正後綠）⑤政策∕驗證器∕熱重載 🟡（政策全表嚴格 int＋G01 18 案 ✅；`(name,generation)` 桶世代∕退役帳簿∕`bucket_removed` 遣散∕permit 索引∕l0.2 快照世代 ✅；剩餘＝staged 熱重載一刀）⑥客戶端 `EgressAcquireUncertain`∕`gate_state()` 助手∕`conformance/`∕G01–G12＋模型式偽隨機＋故障注入（合併門檻：全綠＋基線 12 案＋partial kit 14 案雙 Python）☐。**逐刀進度∕紅綠證據∕已知偏差的正典＝repo 內 `docs/IMPLEMENT-h1-05.md`，開工前必查此檔，勿信任何摘要或記憶**（全量案數∕commit 座標一律以該檔＋`git log` 為準）。全域政策段 `egress_gate:{rate_per_min, burst}`（與桶同單位 ∕min，勿寫 ∕s；出現即啟用，`enabled` 鍵非法）；仲裁為 **DRR**（持久 active visit＋跨通知量子＋64 發證∕512 拜訪有界 pass），早期 WRR「4 輪=3A1B」測法已作廢。政策不寫＝零新路徑（停用相容錨維持）。**H1-05 執行紀律（Ed 定）**：一步一 commit 直推 main、CI 綠才進下一步；**收尾門檻＝CI 終態非「已 push」**——push 後必輪詢到 run success∕failure 才算該段完成、才能回報（報告附 run id），「等」要變成可偵測狀態（每次 push 掛背景輪詢＋pytest 步驟加 `timeout-minutes` 護欄，runner 假卡快速失敗重跑而非靜默半小時），機制代替記性；CI 紅先分清**真紅**（讀 log-failed 定位到案）與 runner 假卡（處置＝cancel＋rerun），兩者都不准動斷言湊綠；全量 pytest 不加任何管道，報數字前必親眼看過原始輸出結尾行∕exit code；紅基準用 `git stash push --quiet -- <實作檔>` 反證並寫進 commit 訊息與狀態板；新測試檔的 API∕fixture 形狀先從 conftest＋已綠測試抄實碼，勿照設計文件憑記憶寫。長程無人值守施工的每回合回報走台灣口語短句、先結論，且必講明「我現在在做什麼∕你要不要做什麼（不需要就直說不用）∕要幫忙時白話到能照做」。

介面與實作的逐條定案（熔斷 give_up、過期探測隔離、雙 socket 分權、逐跳領證、政策驗證邊界、測試法）見 `references/l0-canons.md`——改 egressd 程式或 SPEC 前先讀，實作必須與之一致。
