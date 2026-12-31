---
name: system-rebuild-baseline
description: Use when 分層重建/汰換整個任務域：寫需求基線、凍結舊系統、repo 換軌策略.
version: 1.0.0
author: H
license: MIT
metadata:
  hermes:
    tags: [rebuild, migration, planning, freeze, rollback]
    category: devops
---

# 系統域分層重建：需求基線與凍結程序

## When to Use

- Ed 決定把整個任務域（如房地產全部任務）拆掉按層重建，而不是在舊結構上插中間層。
- 被要求「把現有任務要求逐一寫成需求檔」「現有任務全部停到重建完成」「舊 repo 要不要重建/凍結」。

核心順序＝**先寫需求基線 → Ed 逐份批 → 凍結舊系統 → 逐層新建、逐層驗收換軌**。

## 1. 需求基線（凍結前必做）

- 一個任務一份 `.md`，Ed 逐份檢查（「逐一檢查」＝逐檔批註，不是整份大文件）。
- 每檔固定章節：目標／口徑與參數（含 Ed 定案日期可查證者）／資料源與方法（含已知坑）／排程與程序**現況**／交付／現況快照／**對新系統的要求**（這段是該層驗收標準，請 Ed 重點批這裡）／未決問題。
- 口徑從正典檔抽（task-registry、RESUME、skills），標出處；憑印象的一律標「待補出處」，不硬寫。
- 跨任務規則（輸出格式、路由、白名單、資料池沿用）另立彙總檔，重建時直接做進交付層規格。
- 成品 zip 給 Ed 手機看（repo private 時外部專家也走 zip）。

## 2. 排程盤點＝只認 jobs.json，不信記憶

- 列全：`~/.hermes/cron/jobs.json` **＋ `~/.hermes/profiles/*/cron/jobs.json`**（watchdog/scanner 等衛星的 job 不在 default；記憶裡「ACTIVE」的 job 實測可能早已 PAUSED 或根本在別 profile）。
- 逐支讀 paused/enabled 欄實際值，產出「要停／已停／不在範圍」三類清單；同名撞號任務（不同域共用任務編號）先照 profile 判歸屬再入清單。
- 常駐非 cron 程序（worker、監看程）要另外點名，收尾方式＝等目前批次收尾再停，不 mid-page 硬砍。
- 停一律用 **pause 不刪**，逐支登記原 id／原時程／腳本路徑，之後可逐支還原到新軌或舊軌。
- **pause 只擋下一輪觸發，不等於已在跑的行程停了**：長跑蒐集程（數小時級 crawl∕backfill，含手動 pty 起的）pause 後照跑到底——停蒐集合_pause 後必以蒐集動詞掃一輪 `ps -eo pid,etime,cmd` 收殘留，否則「全停」是錯覺。
- **改任何被 cron 調用的腳本前，先從 jobs.json 解析該 job 實際指向的腳本路徑**：同名複本在 `~/.hermes/scripts` 與 `profiles/*/scripts` 兩處長期漂移，改錯份＝刪了標的告警照刷（job 跑的是另一份，且每輪把條目寫回共用 state 檔）。

### 需求定義交付包標準結構（實戰驗證）
- `baseline_<date>.zip`：`baseline/<TASK-ID>.md` 每任務一支（固定 8 節：目標∕觸發∕資料來源∕口徑∕產出∕投遞∕完成條件∕歷史坑）＋`共同需求彙整.md`（R 編號，每條標層）
- `SEVERING.md` 切割表：每條 R# 三欄＝下層已結案（附規格節∕測號證據）∕上層驗收測∕待拍板。判準＝**I/O 機制歸下層、純邏輯業務規則歸上層**；底層已結案的機制（如抓取失敗語意）上層只測業務結果不重測
- `SHARED-MODULES.md`：共用模組入選＝**≥2 任務用到＋純邏輯無 I/O**（典型：geo∕calc∕calibers∕registry∕norm∕id∕gate∕pipeline∕render∕routing∕watch）；人工複核不自動化，只做覆核佇列
- `L4-acceptance/`：`ACCEPTANCE-SPEC.md` 介面簽名＋`tests/conftest.py` 用 fakes 注入底層依賴（FakeEgress∕FakePool∕FakeClock∕FakeDelivery）＋每任務驗收測一支。**未實作前全紅＝契約**（collection errors 是設計，pytest 加 `--continue-on-collection-errors` 取全紅集）；實作後紅轉綠＝驗收門檻
- 口徑紅線（面積∕樓層∕狀態∕永久主鍵）一律寫成測檔斷言，不寫散文——散文會漂移，測檔不會
- 新來源∕新任務類需求先查 tw-property-listing-scan 技能（正常售）與 tw-auction-property-scan 技能（法拍）內的「新來源進駐閘∕來源登記」参考檔（八站流程∕頻率預設∕源級主鍵）

### 外部覆核（專家）收案要訣
- 覆核方證物測**逐字收編**入 repo（雙方 sha256 比對一致），本地跑＋commit＋CI 再跑一次
- 先 push code 並確認 origin head==pin，**pin 才能等於 CI run 的 head_sha**；送審包隨後再推
- 不採覆核方例示修法時附互斥證明：其例與已锁定證物測的逐字斷言不相容，請覆核方裁決「撤哪一支」；覆核方回「closed」＝收案，其結論不自行加戲

## 3. Repo 換軌策略（Ed 定案的正典做法）

- 舊 repo 一律**凍結不動**：main 停現況 commit＋上 `frozen-<date>` tag，此後零 PR；新系統住**新 monorepo**（域內層＝目錄，不拆多 repo——多 repo 會把 PR 數量頂破「未合併 PR 不得達 2」上限）。
- **Ed 12-14 定案：「通通重建，不要覆蓋」**——域相關**每一個** repo（含基礎設施層，如出口閘門）都新建 repo 從零長；舊 repo（含設計文件 repo）一律 frozen tag 零 PR。設計結論要沿用時**複製副本進新 repo**，原文留舊 repo 不動（證據鏈/對照組價值）。
- **機制中性／語意域內（Ed 12-14 定案）**：判準＝介面簽名拿掉域名詞後介面仍成立→中性機制往下沉。**編號＝通用性順序，中性層沉底（Ed：「L4/L5 中性就該放到 L2/L3」）**：L0 出口、L1 資料基礎設施、L2 排程框架、L3 交付框架（四層全部中性開局，Ed 推翻「rule of three 緩抽」保守版）；域層居上：L4 抓取鏈、L5 口徑、L6 任務實例。域名詞只出現在口徑層；域 repo 以版本 tag 鎖平台依賴，是使用者不是擁有者。中性框架坐在既有 runtime（Hermes cron/send）之上，不取代它們。
- 批量改層號用 regex 互換時，佔位符必選不會撞英文詞的 token（PA 撞過 PAUSED/PATH 兩次，皆人工抓回）；改完必全目錄 grep 复核。
- **legacy freeze 快照（關鍵，缺了「舊的隨時可復用」就是錯覺）**：大量功能載體不在版控——`~/.hermes/scripts`、各 profile scripts、cron 指向的裸路徑。凍結時把散落腳本全數推入凍結 repo＋做一張每支 cron 的 id／時程／腳本路徑對照表（細部同步範圍細節見 hermes-state-backup）。
- **換軌開關，絕不雙軌**：新舊軌的抓取鏈不得同時打同一網站（同站併發就是封鎖根因）；要復用舊軌先停新軌對應抓取。
- **提速只准調出口閘門（L0）政策檔**：新軌任何抓取一律經出口閘門被認可客戶端領證；嫌慢只改政策檔的桶速率∕突發值，禁繞閘直連、禁另開直連通道、禁加併發繞桶（Ed 令：「不可以跳過L0，由L0控制流速即可」）。「直接啟動」批次＝照走閘門由速率自然限流，不是加速手段。
- **新軌排程上線＝恢復任務，先宣告後執行**：若該任務在用戶先前的「全停／暫停」範圍內，把新軌排程建進 cron 事實上是復活一個被停的任務——回報時必須明寫「這等於恢復 X 任務」取得明示核准，不得以「換軌是計畫內步驟」自行啟動。
- **對用戶提問∕回報禁用內部代號**（軌道名∕層號∕桶名∕policy sha 類）：每個代號未先給一句白話定義就出現在問句＝會被退回「這是什麼？」；涉及新舊系統並存時，一律寫成「舊的每日X點看價排程（cron <name>）」這種可指名形式。
- **多項拍板菜單的標準格式（被退回「看不懂」後的定稿形）**：逐件＝白話比喻講一件（例：舊倉庫∕新倉庫）＋「選∕不選各會怎樣」＋我的預設建議一行；技術代號只准出現在補充行、絕不在問題主體；結尾給回覆格式範例（「1搬、2留檔、3准」之類）讓用戶一行回完。用戶回「看不懂」＝整份改寫白話，不是補更多技術細節。
- **「保留、不忙時再問」的擱置案＝三件套落檔再收線**：~/TaskXXXX/ 說明檔（拍板件＋實據＋建議執行順序＋屆時問法）＋task-registry 一行＋記憶一行，缺一之後壓縮就丟；落檔後不催不追問，到時機直接拿同一說明檔攤開問，勿憑記憶重講。
- repo 凍結≠資料備份：DB／池留原位（D 碟），新系統新 DB＋遷移、舊 DB 唯讀保留。

## 4. 停機代價要先攤、再確認

全停清單旁必附代價清單（資料凍結點、漏接的成交/降價訊號、快照斷檔、告警靜音），讓 Ed 逐項確認過才算核准；建議同時問是否對使用中的聊天群發暫停公告。重建完成前所有該域任務（含一次性查詢）一律不接新工。

## 5. 逐層交付（規格→實作→測試，每層交外部 AI 審查）

- 每層三件套：`docs/SPEC.md`（介面逐參數表：型別／必填／預設／失敗語意）、最小實作、覆蓋所有功能介面參數至少一次的測試（Ed 明示要求）。
- 規格必附「測試覆蓋矩陣」（介面×參數→測試名對照）＋「已知未測」誠實清單——沒有矩陣就不宣稱全覆蓋。
- 測試必須真的跑過、時間敏感者連續兩輪全綠才可宣稱通過；規格寫完沒跑過 pytest＝不得宣稱任何通過。
- 合規：開發與測試流量只打 127.0.0.1 本地 fixture server，不碰外部真實網站、不做 TLS 攔截（Ed 合規紅線）。
- 交付形式：Ed 12-18 定案——交付一律直接給 **含完整 commit SHA 的 GitHub blob 連結**（指到檔，禁只給目錄或不完整連結），重要文件另附檔案本體（zip/TG 附件，排除 .venv／快取／稽核檔）。repo 建立與推送等 Ed 裁決（PR 不累積規則）。
- **回報尾列待辦每項附白話一行**：這是什麼∕誰做∕做完會怎樣——只寫條目編號或術語（「A6 人工驗收」「三要件」類）會被退回「我看不懂呀」；解釋用具體例子，不定義新名詞讓 Ed 猜。
- venv：不動 Hermes 預存 venv；用 uv（`~/.hermes/tools/uv-*`）新建專屬 `.venv` 裝依賴，避免污染與升級互踩。生產 runner 跨層 import 報 ModuleNotFoundError 時，先逐 venv 試 `import X` 定位「哪個 venv 缺哪層模組」，用 sys.path.insert(各 repo 根)＋選對 venv 解決，勿急著 pip install 把跨層套件裝進單一個 venv（會掩蓋分層界）。

## 5b. 外部審查輪（收到審查意見後的标准循環）

- **逐條先驗證再裁決**：每條指控先讀到程式碼實據，才回採納／調整／拒絕＋技術理由；不得照单全收，也不未读先辩。
- **審查原件唯讀**：外部審查檔一個字節都不動，答復另立 `REPLY-*.md`；引用其欄位/介面指控時先讀被指控 repo 的實碼取正典欄位名。
- **審查撤回先前要求（scope withdrawal）的收口法**：被撤的機制要從 SPEC 與程式**全文刪除**（API 名、狀態機、狀態欄位殘字都要清），SPEC 加「vN→vN+1 對照」節說明刪了什麼∕為何∕刻意遺留的限制（如崩潰可遺失工作）；並寫負向測斷言被撤 API 不再匯出（`assert not hasattr(mod, "removed_api")`）——只註記不刪，下輪審查照樣打殘字。
- **本地缺驗證套件的绕行**：schema 驗證器（jsonschema 類）本地 venv 裝不到時，自寫**只覆蓋自家 schema 用到關鍵字子集**的驗證器，測試 try-import 真套件∕失敗走備援——CI 乾淨安裝必走真驗證，本地備援只擋開發期。層 repo 自家 .venv 沒測試依賴時，直接拿同專案另一層有依賴的 `.venv/bin/python -m pytest` 跑。
- **高風險項先出設計稿**（寫進 `docs/DESIGN-*.md` 進 repo）經 Ed 拍板再實作；設計稿需含因果鏈、取捨表（讓 Ed 能二選一）、崩潰路徑收尾、魔法數字可推導——这是 Ed 對修正方案的既定標準。拍板落地後立即把設計稿狀態行改成「已准＋已實作（指向 SPEC 節號）」——留「待准」字樣會误导後續 session 重開已結案的決策。
- **執行草案（規格凍結→動工前的第二道准駁件，Ed 會轉外部專家審）**：寫前必通讀將動的每個檔案——改動逐檔／逐函數／行號錨定到基底 SHA（目錄級／模組名級的草案會被退回「請寫詳細」）。固定包含：因果鏈、介面欄位變更表（新增欄一律可選＋「欄位缺席＝行為逐字不變」＋專測，向後相容靠語意不變、不另建第二套計數器）、狀態機含崩潰路徑、每個魔法數字附推導式、編號測項矩陣（介面單元 T／整合 E／具名 CI 閘分列，含反假綠宣告）、灰度順序與回滾開關（回滾成本要可推導，理想＝政策檔一行）、自攻section「最脆弱 N 點請專家優先打」、交付定義 of-done（每項＝可觀察產物）。骨架＝`templates/exec-plan-for-expert.md`。純文件輪以 docs-only PR（零代碼）入 repo docs/reviews/，blob 完整連結＋檔案本體同發。
- **CI 分層依賴界＝收集地雷，推 PR 前先在「精簡 venv」重現每個 job**：各 CI job 只裝自己宣告的 extras（unit job 不裝 browser 類依賴），新測檔在模組頂層 import 到下層模組→unit job 收集即爆，而本地全依賴 venv 全綠照樣漏掉。推前用只 `pip install -e '.[dev]'`（不裝 browser extra）的乾淨 venv 跑一次全量 `pytest tests -q`，合法 skip 只准是歸 browser job 的測項。模組的硬依賴改**延遲匯入**（匯入期可選、真連線才拋穩定錯誤碼），不要拿 importorskip 掩蓋——「skip 不得視為通過」是 Ed 的 CI 閘紀律，被 skip 的測項等於從驗收數消失。跨腳本共用的接線件（時鐘∕guarded∕parser 埠）下沉進域 repo 的**套件層共用模組**，腳本一律從它 import——scripts 目錄不是可匯入層，unit CI 匯入腳本即爆；排程腳本「import 本檔必須無害」，下層（L1∕L0）import 全部延遲到 main()。
- **執行節奏**：開工前先打回滾 tag；一條審查意見＝一支 commit＝跑一次**全量** pytest；全綠才推。全部程式修完再一支 docs commit 把 SPEC 逐節對齊實作（方法表、狀態機圖、驗證邊界、測試矩陣、誠實未測清單）＋升 SPEC 版號。
- 介面有增動時同步：`interface_version` 遞增、REBUILD-PLAN 摘要節改成正典欄位名（總計畫檔殘留舊欄位名＝審查者打的第一刀）。
- **假件埠必與真 pin 同形**：假排程器∕假投遞全綠而真整合全斷，是代價最高的缺陷類——宣告∕接線任何下層埠前 `git show <pin>:<module>` 讀實際回傳型別再寫假件（真回物件就拿物件當准入判，不可拿便利字串頂替），且每個下層埠至少一條真 pin 整合切片作證（真槽生命週期／真 Receipt／真池語意，假件測不到）；自家 fake 的簽名追真契約改、測斷言跟著新契約走，不是實作退回遷就舊假件。
- **回複佇列型假件：斷言「不該再發生第 N 次呼叫」不要用佇列長度∕游標斷言**——假件未必從來源列表 pop，長度恆定、斷言恆綠。正解＝在「不該被摸到」的位置放 Exception 物件當 canned reply，假件取出即拋、測即紅；停止條件（空頁收尾∕上限）才有真訊號。
- 有 CI 後結案前要實跑驗證：`gh run watch <id> --exit-status` 只證明退出碼——**綠徽章≠承諾的測有跑**，還要抓 job log（`gh run view <id> --log`）grep `tests collected∕passed` 與期望數對帳。pipe 到 tee∕tail 的 pytest 退出碼會被下游蓋掉，collection errors 照样綠→pytest 管道一律 `set -o pipefail`；整合依賴的共同注入（pin PYTHONPATH∕SYNC 旗標等）放 **job 層 env**，step 層 env 會漏掉未聲明的步驟（collected 步驟裸跑→縮水計數顯示綠）。X 類 optional 閘另立步驟標示，不與核心閘混算。本地 venv 可能無 pip，pyproject 驗證改 tomllib 解析＋測試套件跑過為準。
- **可審核規格書（設計稿升版 vN 交外部審查）固定結構**：§0 錨點表（repo URL／本機工作目錄／基線 commit／SPEC 版號／現行測試基準案數＋合規包案數／政策與介面的實際欄位名正典／本次動到的檔案清單／合規紅線）＋介面定義逐參數表＋編號測試規格（IF 介面案＋FN 功能案，每案前置／步驟／斷言三欄）＋「審核者重點檢查清單」（冪等、競態、定理常數等請對方逐條打勾）＋待拍板清單。
- 升版原地改寫同一支 `docs/DESIGN-*.md`，**檔頭與 §0 必自述版本關係**（vN 取代 vN-1、vN-1 原文保留在 commit X）——Ed 會照查「改前版還是新做、規格內有沒有寫」，文件內沒寫＝退回。
- 寫規格前必讀政策 example／schema 實檔取**欄位名與單位正典**再落筆——憑記憶寫欄位名（單位 ∕s 對 ∕min 寫錯）＝外部審查打的第一刀。
- **外審附證物測（expectedFailure 見證式）的處理法**：先在他方 pin commit 上跑他附的 harness 再定性——`git archive HEAD` 解到獨立目錄＋獨立 venv `pip install -e .`；控制組綠＋見證全 expected failure＝指控成立可引用，否則退回要求重測。修好某項後 harness 會報 unexpected success 變紅→這是驗收訊號：把該 witness 去 decorator 收編進我方正規測例；若選擇「刻意例外」，要同修測試與被保證的文件，不得靜默刪測。
- **送審包（REVIEW-REQUEST 文件）＝每輪覆核的固定交付物**：`docs/REVIEW-REQUEST-*.md` 入 repo，結構＝檔頭 pin 代碼 SHA → 逐項發現「修法＋綠測證名」對照表 → 外審證物檔指紋（sha256）作零改動證據 → 重現指令（clone＋detach＋venv＋pytest，標 expected 案數）→ CI run id 與各腿終態 → 誠實限制清單 → 範圍紅線（明列不得再提出的要求）→ 結論要求「逐項 closed 或提出在 pin 版可重現的觀測違例新證物」。給 Ed 轉外部 AI：含完整 SHA 的 blob 連結＋檔案本體同發，**另附一段可直接複製轉發的成稿**（內含文件連結、pin SHA、要對方回覆什麼）——讓 Ed 自己組裝交接內容必換來「看不懂你要我做什麼」。骨架＝`templates/review-request-package.md`。
- **送審檔 pin 自引用**：檔頭 pin＝最後一支含程式（含 SPEC 同步條文）的 commit，不是文件自己的 commit——先 commit 程式拿 SHA，再寫文件、以 `sed -i` 把 pin 佔位換成該 SHA，最後才 commit 文件；文件若引用自己的 commit，覆核者 check-out 到的是含文件、未必含修復的樹。
- **程式與文件分兩段 push**：pin commit 先單獨 push，輪詢到 head_sha **恰等於 pin** 的 CI run 綠，之後才 commit 送審包再 push——code＋docs 一次推，CI run 的 head_sha 落在 docs commit，pin 精確 SHA 零 run，覆核者會以此拒認證 CI 宣稱。送審包列兩個 run id（pin run＋docs run），以 `gh run view <id> --json headSha` 自證 head_sha==pin。
- **CI run 歸屬**：push 後用 `gh run list --json databaseId,headSha` 以 `select(.headSha=="<本次 HEAD>")` 篩出 run id 再輪詢到 completed 終態——直接取列表第一筆會把舊 run 當成本輪終態。
- **反複雜性裁決**：Ed 定調「不是絕對必要，不要越搞越複雜」時，修復一律限既有模組內最小修改——不得為過測新增持久化／佇列／跨行程復原等契約外機制；覆核者自述「not a request to restore X」視為範圍聲明，照單收會把已撤機制撿回來。
- **外審證物測同場收編**：證物測檔逐字收進 repo（協定禁改，依輪次命名如 `tests/test_contract_gaps_rN.py`），cp 後以 `sha256sum 原件 副本 | awk '{print $1}' | uniq -c` 得 2 自證同一，送審文件照錄其 sha256 作零改動證據，並與自家測在**同一 CI job** 跑——覆核方的「run the original suite and the new suite together in CI」是收案條件。历轮已收编的逐字证物测自此是 suite 的一部分：**后续轮改编码/契约前先枚举旧逐字测断言的旧形状**，选不破坏它们的修法（见下条哨符 escaping）。覆核者**建议的修法形若與其自備的逐字鎖定證物測互斥**（例：提議「每側一律 wrapper」卻自己鎖死「原值直出」斷言）→**採要求、拒例示**：用不破壞兩造的不變性達成法，送審文件附**互斥證明**（兩斷言逐字並列＋推導），並要求對方指定作廢哪一支；覆核者對「for example」型建議收到互斥證據會自行撤案，默默偏離或直接照抄例示都會再蕩一輪。
- **「state explicitly」型覆核要求**（如 pause 是否擋 manual）答案要寫進 SPEC 條文＋對應專測，只在送審文件留文字＝下輪照紅。
- **回覆宣稱「SPEC 已補」之前必須已實際 patch**：改檔＋grep 到條文＋入 commit 才可在給 Ed 的回覆裡寫「已在 commit 內容中」——先宣告後補寫，一壓縮就忘，下輪覆核照紅且自損信用。
- **真站人工驗收輪（離線 CI 全綠→真站單次手動跑，須 Ed 核准後執行）**：開跑前查現況三點——daemon（`pgrep -af <daemon>` 讀實際 args：socket∕policy∕state-dir）、政策檔（域名→桶映射∕rate∕burst，核帳只能對「實際部署中」的政策）、生產 selector（grep adapters 取實際 querySelectorAll 字串，勿用範例 selector）。跑單次 CLI 後**先列產物目錄取實際檔名與欄位形狀**——產物檔名∕kind 名以實檔為準，文件範例名（diagnostics.jsonl∕header∕dom_summary 類）直接假設必踩空。核帳＝audit 行差分：跑前 `wc -l < audit` 存檔→跑後取新增行逐行 parse：upstream 請求數（acquire_ok∕complete＋狀態碼）對桶額度（rate∕burst 是否一趟內合規）、acquire_deny＝白名單外域被擋屬預設行為**不占額度**、violations 應為 0。產物驗證清單：`selector_hits` 對歷史實測卡數、`incomplete=false`∕dropped=0∕transport 計數全 0、目錄 700∕檔 600、機密洩漏探測（在產物檔搜 cookie∕authorization 等字樣）零出現。回報＝核帳表（請求數∕額度∕deny∕violation）＋產物清單兩塊。
- **Ed 對規格條目的治理裁決即時入檔**：裁決（例：原始產物不限任務∕欄位全可存∕保留至 Ed 說刪、N 天未用開機掃描問一次）→寫治理 md 升版附檔、狀態由「禁用」改「可用但非預設」；技術上限（獨立目錄∕0600∕單檔截斷）保留在代碼，政策裁決不寫成代碼閘。
- unittest 載入不了絕對路徑的測試檔（当成模組名 ModuleNotFoundError）→把外審檔 cp 進目標目錄以模組名跑。
- **外審附「在 head 直接 FAIL」的執行時探針**（非 expectedFailure 見證式）：先在 pin 環境原樣重跑探針，重現率即裁決依據（全重現＝全採納）；收編後不得 xfail∕skip，結案要求是探針變常規測。**整合證物測對下層採硬 import**（拿掉 importorskip）：缺件＝collection error——skip 會把整檔未收測項從驗收數藏掉，覆核者據此判「CI 綠不證明 N 測實跑」。
- **多輪覆核的對照表進 SPEC 尾，編號一輪一節**（每節逐項「判定＋修法＋證據測檔名＋未採項理由」）——只散在 PR 留言裡，覆核者與後續 session 都找不到送審正典。覆核者給「實作 or 宣告出範圍」二選一時：**正式發布的任務路徑預設選實作**，判定與理由寫進對照表；選便宜那邊（縮範圍）要向 Ed 明示。收編後除跑自家 suite，**另以逐字外部原件在 pin 環境重跑一次**（倉庫內副本綠≠原件綠，兩邊都要有數），回報時報「外部原件 N passed」作零改動證據。
- **契約衝突類指控（你宣告的絕對保證 vs SPEC 明文的 escape hatch）必二選一収口**，嚴格派為預設（Ed 池政策「只准更新禁刪」同此）；遷移檔執行任意 SQL 就是無刪除鐵律的後門，用白名單格式而非正則關鍵字把關。
- SQLite 新庫預設 `synchronous=FULL(2)` 不是 NORMAL(1)——「值已是預設就跳過 PRAGMA」的寫法會令文件承諾的 NORMAL 從未生效且被 CI 常數遮蔽；環境變數控制的 PRAGMA 一律顯式設定＋讀回驗證，且默認路徑要有不被測資常數遮蓋的專測。
- **外審附「實作補丁套裝」（代碼對齊包）的套用輪**：python `zipfile` 解壓→逐檔 CRC/sha256 對照上傳原件（**同檔重送先比對再消費**：CRC 逐檔相同＝同一包重送，視為同一輪不重跑，並直接回使用者「沒漏/重送」）→`git checkout -b <br> <pin>`→`git apply --check`→apply→逐檔 `cmp -s` 對包內參考成品 **byte-for-byte** 全 MATCH 才算套用成立→全量 suite＋具名閘綠才 commit/push/PR。專家文件數字與其自家補丁不一致（如 min-tests 文件寫低、補丁寫高）→**照較嚴的實作**，回覆中明示不一致請對方下輪對齊文件。
- **跨 repo pin 鏈**：下游 workflow 的 pin 佔位必須是**不可匹配的魔術字串**＋一步 `test "$(git rev-parse HEAD)" = "$PIN"` 等值檢查——未填必紅，才不是假閘；流程＝上游補丁全綠→squash 合併取完整 SHA→sed 填下游佔位、單獨一支「ci: pin …」commit→push 開下游 PR→CI 日誌證實 pin checkout 與等值步有跑。下游整合測在 pin 未合併前可先用**已套補丁的上游工作樹**（env 覆寫路徑）本地預跑，合併後再換真 pin，省一個來回。
- **AF_UNIX socket 路徑長度**：daemon/UDS 測試在長 TMPDIR（scratch 類基準目錄）下報 `AF_UNIX path too long`（socket 名含 tmp_path 全徑，上限 108 字元）——先 `TMPDIR=/tmp`＋`--basetemp=/tmp/短名` 重跑再定性，這是環境形狀不是補丁缺陷；CI 端 `/tmp` 短路徑本來就綠，本地全量勿掛長 TMPDIR 跑（會整批假紅）。
- **抓 CI job 日誌對帳**：`gh pr checks --json name,link` 對 push＋PR 兩條 trigger 會各列一份同名 job——先把 JSON dump 檔再用 python 挑 job id（`--jq --arg` 帶含空格名稱會炸 positional arg）；對帳 grep 必含「N passed」摘要行＋閘工具輸出行（`executed=…, skipped=…`），時間可疑短的 job（裝兩 repo 卻 <1 分鐘）一律讀日誌後才可宣稱通過。

## 5c. 規格審查輪（審查標的＝提案∕骨架，未動工）

- Ed 對提案階段的指令預設「改規格、不要動工」：可動的只有規格文件與測試 kit（fixture∕conftest∕欄位對齊契約），實作零啟動——未實現層的紅契約測**保持紅**，不得為了suite變綠搶動工；kit 完整性（缺件 fixture 補齊、九vs八計數、斷言對齊契約）屬文件級修復可做。
- 覆核的 blocker 指控先對 pin 層**原始碼**跑最小重現探針（tempdir＋直調），把重現輸出寫進規格對照表作證據——專家附的 repro 要跑過、不只引用；正反兩向都做（危害反例＋修法正例）。
- 規格引用下層 API 前以 `inspect.signature` 讀 pin 實碼參數——文件沒寫的參數（如重放鍵）可能存在，憑猜漏寫＝下輪被打。
- 規格內做逐條處置對照表：覆核編號｜判定（採納＝已修規格∕採納新增契約∕擱置）｜動到哪個節；升版原地改＋檔頭自述「vN 整併了哪輪覆核」。
- 修約的反例測**打真 pin 下層**（`pytest.importorskip`），當日即綠＝契約層證據；上層 fake 替身不數（fake 測不到真池語意，C1/C2/C7 類必真庫）。
- **擴充建議（X 型∕可選項）處理法**：研究但先不改規格——給 Ed 逐條清單「採納（範圍到哪）∕不採納＋理由∕擱置＋啟動條件∕要回饋專家的缺口」，逐條准駁後才動規格（Ed 慣例：擴充項逐條等確認）。參考包內建的保守預設（門檻∕只讀宣告）若與我方契約同構，可只採**介面詞彙**入規格、實作照擱置。
- 外審附**可執行參考包**收案：解壓 scratch→`sha256sum -c MANIFEST`→離線跑其 verify∕pytest→**逐檔讀完模組原始碼**（外部碼先審後評，順手查有無副作用∕特權操作）→對照我方契約找同構∕缺口（缺欄位要回報給專家）→連 manifest 存證進 `external-refs/`，不入驗收包、不併源。
- 產出包 zip∕unzip：本環境無 zip 二進位，一律 python `zipfile`（排除 __pycache__∕.pytest_cache∕.venv），回附後驗 infolist 確認 fixture∕reg 有進包。

## Pitfalls

- 停機範圍寫成「憑記憶的任務清單」→ 漏停、誤停。只認 jobs.json 實查值。
- 需求檔把「對新系統的要求」漏掉 → 基線變存檔，之後每層驗收沒有依據。
- 凍結只打 repo tag、不收散落腳本 → 舊系統實際上不可還原。
- 壓縮摘要的[進行中]標籤會劫持舊任務：重建期間開工前一律以最新用戶訊息＋任務目錄 mtime 重新錨定。
- **摘要宣稱「某缺件待修」→先對帳倉庫與 PR 狀態再動手**：main 可能已悄悄走過摘要時點（修復已合併）。把「出錯的執行產物時間戳」對「修復合併時間戳」——執行早於合併＝那是舊碼行為，別重複修、別重複開 PR（重複刀會撞已合併內容、白燒一輪 CI）。
- **啟動會打外部流量的驗證∕重跑前，先讀事件封存檔與各 cron 暫停原因**：某源被標∕被封期間被明令不碰，驗證跑要用任務篩選只跑不碰該源的腿（閘門擋得住，但別讓它擋——被擋的重試迴圈會刷爆帳本）。發現已在跑的行程違反封存令＝立即 kill，「等目前批次收尾」的禮節讓位於封存令（那是資料完整性規則，不是安全規則）。
- **層表≠階段表，回報勿混報**：重建計畫通常同時有「分層表（L…）」與「階段出口表（P…）」——「各層本體完成」被講成「計畫完成」會把換軌觀察期、新舊軌並行 diff 簽收、出口閘驗收等未結案項藏起來，用戶會拿原計畫退回來。回報進度前逐條讀階段表，列「已做∕未做∕卡點（在等誰的指示）」；「本體完成」字樣必須同時附階段表剩餘項。
- 決定某機制「做不做∕做到什麼語意」前，先查既有 SPEC∕正典文件有沒已裁決的同主題條款（例：域名 IDNA 早已裁 (b)）——重新發明＝跟已定案打架；新裁決要原地改寫該節並自述「第 N 版、取代前版、為何」，不是另起一節。
- 服務／daemon 建構類：
  - 回傳物件含內部欄位時回清洗**副本**——對存入狀態的同個 dict 做 pop 會破壞內部邏輯（reaper 依賴欄位被彈掉→全量崩潰）。
  - 時間斷言一律 `time.monotonic()`——WSL 牆鐘會被 NTP 回調，`time.time()` 差值可能為負。
  - RPC dispatch 要有兜底 `except Exception`：回錯誤回應＋traceback 寫 stderr；未捕異常會無聲關連線，測試只剩空回應的無歸因 JSONDecodeError。
  - daemon 行為可疑時手動起進程、抓 stderr 看真實 traceback，不要從測試套件的症狀倒推。
  - 子進程測報 `ModuleNotFoundError` 先 grep 測試檔 `-c` 字串裡寫的模組名——子程代碼內打字錯遠比 sys.path 常見；子進程非零時必把其 stderr 印回父程，否則紅燈無歸因。
  - Popen 測資時序：先 `proc.wait(timeout)` 再 join 管線讀者執行緒——`poll()` 與進程回收有競態會回 None，管線 EOF 只在進程終結後保證；逾時走 kill＋reap 再判失敗。
  - 放寬／收緊參數校驗或改簽名前，先 grep 規格、測試、客戶端三處 call sites——三方口徑最常不同步，測試最後才知道。
  - 對既有碼掛新钩子：先 read_file 讀目標區段拿**實際**簽名/文本再 patch——凭記憶寫的 old_string 與參數名必不中；新事件/新欄位落地前先對齊既有狀態類別的真實欄位名，lint 綠不等於語意對得準。
  - 喚醒/通知鎖契約要含**啟動與重播路徑**：所有可達 cond.notify/notify_all 的代碼路徑必須持鎖——建構期重播舊帳簿事件（GEP→退役→遣散）同樣觸發通知，啟動時單執行緒、無等待者也不能省，未持鎖 notify 直接 RuntimeError。把建構期載入與運行期熱重載置於同一把可重入鎖下，兩階段鎖慣例一致才不用逐路徑記憶誰持鎖。自家套件全綠不代表此路徑有覆蓋——獨立外部合規包專打這類啟動路徑。
  - **daemon 測試叢的洩漏單點收尾**：harness 的重啟 helper（reopen/restart 類）覆寫 proc handle → 舊代 daemon 無主常駐（每個幾十 MB，一天施工可積近百個）。正解＝每次 Popen 登記進 harness 模組層清單＋session 級 autouse teardown 肅清所有仍活的；重啟路徑只精準回收「同識別標識（state-dir∕socket 路徑比對 args）」的舊代，切勿全面肅清——會誤殺其他測試故意併存的 daemon。
  - **自我掃描必自hit**：任何拿自家正典字面值掃自家 repo∕程序清單的防衛測（禁字串掃碼、`pkill -f`）都會命中掃描器自身——目標字面值一律用字串串接構成（`"5"+"91"`、`"egr""essd"`），掃描白名單範圍要明確（如僅 tests/fixtures 准假 ID）。pkill 自比對會自我 SIGTERM（工具 exit -15）。
  - 多項回執∕清單斷言先按識別欄位 filter 再取項（`next(i for i in items if i.platform==x)`）——`next(iter(items))` 會抓到未註冊來源的失敗項，紅的是測例假設不是實作。
  - 佇列∕受理檢查要在**交棒瞬間重驗**：等待期間條件會變（斷路器轉開、任務被 pause、依賴失效），入隊時通過≠取得資源時仍該通過；只在佇列前單點檢查必然放行過期決定。等待迴圈於取得資源前重跑同一檢查、以穩定原因碼回拒。**回拒≠收尾**：任何「未獲槽而離開佇列」的路徑（交棒拒批、逾時）都要持鎖下把自己出佇列＋`notify_all()` 再返回——被拒的頭部條目滯留會永久卡死後續同級新工作（無槽佔用仍 `slot_timeout`、`is_idle()` 恆假）；新增移除路徑時逐條補喚醒義務。
  - **啟動∕對帳先於受理**：生產配置在完成 startup 對帳前受理新工作＝同類缺陷；以顯式閘（穩定原因碼或 `bad_state` 拒絕啟動）取代靜默跳過——必要依賴參數缺失時靜默略過對帳等於謊報就緒。
  - **跨庫兩步（套用到 A 庫＋登記 B 庫帳本）必把登記寫在前**：先持久寫 hash 記錄再動真庫——登記失敗→真庫未被觸及、不變性完好；登記成功但套用前崩潰＝pending，下次比對 sha 自我補套；先套用後登記則留下「已套用無追蹤」，之後內容被改也擋不下。已套用∕pending 的記錄 sha 不符一律拒。
  - **「缺欄」用值 sentinel 表示會被合法值吞掉**：缺欄標記（如 `{"__absent__": true}`）的形狀可以是合法 payload 值，以值比較判缺失會令「移除該值∕加回」整段消失於變更史；正典判準＝**diff 條目存在＝變更**、逐欄以「在與否」比較，首插 old 側一律缺欄標記（不存在≠null）。存在性比對後還要看**方向**：兩側皆序列化成同一 marker 時，移除與還原編碼同形、讀者判不出哪側缺——設單一序列化器做 escaping，**危險集合＝標記本身 ∪ 該序列化器一切可能輸出的形狀**（轉義像＝單一鍵 `__present_marker_escaped__` 物件→值恰為此形亦須轉義）——只把標記單值列入危險集，轉義像會與同轉義形的合法值同形，下輪覆核再打一輪地鼠。危險集合有限可判＋轉義像恆屬危險集 ⇒ 可證**全局單射**，把證明寫進 SPEC；removed＝[轉義值, 標記]、restored＝[標記, 轉義值]，diff 與首次插入等不同寫入點全部走同一序列化器，杜絕第二套編碼漂移。層未上線∕無舊讀者時直接改語意在 SPEC 註明，不偷偷換契約。
  - 破壞性清理（pkill 等）被核准閘擋下＝未獲同意，勿重試勿換寫法繞過；驗證洩漏修復改用**非破壞性差分**：跑前存 pgrep PID 集合→跑全量→跑後 `comm -13` 集合差，證「本輪新產生且仍活＝0」即可宣稱修復見效，舊孤兒留給使用者決定或重機自然消失。
  - 自我監控：「等某外部終態」（CI∕下載∕背景工作）必須是可偵測狀態——掛背景輪詢＋上限，收尾門檻設在終態而非「已送出」；每回合被問「完成了嗎∕為什麼停」先查實證（date∕git∕CI∕ps）再回，不憑印象。
- 無人值守回合（cron／背景通知啟動、無在場使用者）的核准政策會擋 heredoc 內聯腳本（`python - <<EOF` 直接 BLOCKED）→ 先 write_file 成 .py 檔再以直徑路徑 python 執行；write_file／patch／一般命令不受影響。
- 同一核准閘也擋「以 exec/compile 字串改寫被測腳本源碼」的髒測（視為未同意，Silence is not consent，勿重試勿換寫法繞）——要測腳本狀態機就把外部路徑（登記檔∕狀態檔∕輸出目錄∕投遞目的地）全做成環境變數可覆寫＋DRY=1 乾跑，測資與生產共用同一變數名，逐分岔用正常執行驅動。
- 同一政策也 BLOCK 一切遠端寫入（`git push`∕`gh pr merge`）與 `python -c` 內聯碼 → 通知觸發的回合不要把合併∕push 排進計畫；本地全綠即如實回報「只差合併∕push，等你在的回合」，等有在場使用者的回合再推。勿找繞道寫法——同一輪換第二種寫法照樣被擋，試兩次即停。
- `write_file` 覆寫既有檔前，本 session 必先完整 `read_file` 該檔，否則 `stale_write_blocked` 拒寫 → 被拒就 read 全檔→合併→重寫，勿繞道 shell 硬寫。
- **patch 工具的 old∕new 含字串常式轉義（反斜線、引號）時，JSON 往返會使修復 patch 變成 old==new 被拒、或把 `\"` 原樣寫進碼弄壞字串**——凡改到字串常式，同輪必 `py_compile.compile(path, doraise=True)` 驗證；修轉義本身改用 python `assert bad in s; s.replace(bad, good)` 直接改，不透過 patch 工具。
- **patch 工具的 old_string 必須圈住完整取代範圍（整行）**：old_string 恰為某更長行的行首前綴時，取代後該行殘尾會接在新文本後面拼成一段掛文——改行首級文本時把整行（含行尾）放進 old_string，並讀工具回傳 diff 確認沒有孤詞殘留。
- **execute_code kernel 中途崩潰的 cell，其崩潰行之後的賦值全部不存在**（崩潰前已執行的保留）→ 跨 cell 沿用大內容（PR body 類）先 `try: var except NameError:` 帶重建分支；helper 函式必須定義在使用它的語句之前，同 cell 內先賦值後才可用。
- LSP／ty 對 dataclass `Optional` 欄位的嚴格告警（None 不可賦 str）屬型別註解噪音，runtime 不受影響——先跑實測定性，別照診斷改碼；匯出清單先寫、模組後寫造成的 import-not-found 是時序假警，模組補齊後以 import 實跑為準。
