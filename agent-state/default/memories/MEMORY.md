LINE bot token 在 default profile secrets 檔根目錄（systemd 看不到 exports）。
§
無 image-gen；無 CJK 字型→產圖只用英文。LINE 不支援附件→檔送TG＋文字通知。
§
LINE 群組 C3201eb06f757ac043500590b43cb4ddd=購物/房地產研究室（唯一人類Ed；agent名H）。TG群無回應≠沒接通，驗證用 hermes send。
§
Gateway 自動開機；全量重啟只從 Ed 終端機（優雅 SIGUSR1 defer）。LINE webhook→:8646；診斷 journalctl -u hermes-line-tunnel。`gateway run` 不寫 gateway_heartbeats 表（僅 tui serve/ws 寫）→stuck_check B 已改讀 state/gateway.lifecycle.json sentinel（12-31 定案，原 B 開機後必假陽性）。
§
通知路由（Ed 12-10定案）：任務結果→對應LINE（可＋TG雙投）；cron/系統/管理→只TG Home；sysops管家只發 TG Home DM 6492216968、禁進房地產群 -1004465846558；scanner/watchdog tgwrap 預設群ID屬正用勿動；系統類在 sysops profile（12-06）。
§
遮罩層在磁碟檔改寫憑證樣式（XXX_TOKEN=值、credential URL範本 oauth2:%s@host 都命中→%s變***）→交付腳本前必用 python 讀 bytes 數 ***；驗證只用 len/sha。
§
資料>30MB→/mnt/d/h-data。
§
Ed 優先規則：新請求>排程；可提早/暫停讓路，成本高先告知等多久。
§
Ed 要求(10-29)：上下文壓縮前先告知＋預估時間。
§
Ed 規則(10-31,11-02修)：每任務在 ~ 自建子目錄存檔案（掃描產出即同步任務目錄）；任務四=~/Task4。scratch TTL 72h 非持久；安裝在 ~/.hermes/hermes-agent（補丁已重打）；webapp 開法=webapp_open.sh
§
教訓：「以X為中心」類開工前 Overpass＋實價 geocode＋掛牌 pin 三源定錨，兩源差>100m 停（1127A 偏 ~650m）。
§
資料池政策（Ed 11-04）：池只准更新禁刪，刪須問Ed；動工前查 pool_registry.json 新鮮度閘，STALE 覆核後才可引用（11-14）；看門狗 ur-lvr-pool-fresh-watch 1日09:00→TG Home。
§
PDF僅 toolchain python。
§
Ed 規則(11-07)：新任務必先檢驗舊池可否沿用；僅「舊池篩選條件不嚴於新任務」才可沿用，凡舊池經比率/白名單/geo預篩者非族群、禁沿用；不確定一律重掃（3D 級聯漏件＝複用 3A 比率前95預篩池）。
§
Ed 規則(11-07、11-13修)：報告條目編號用永久識別號＝591 完整掛牌代碼（例 20993725，禁流水號 6A-xxx）、實價用內政部案號；流水號制仅留舊報告。
§
開機看門狗 hermes-boot-status→TG Home；systemd PATH須絕對路徑。GitHub(12-01接)：gh=~/.local/bin/gh、帳號edwei-2021。H狀態備份(Ed 12-01)：repo hermes-agent-20261018/agent-state(含tasks/任務目錄)＋cron hermes-home-sync；**所有更新走PR**：sync推agent-state-sync＋sync-* tag開PR、main禁直推、合併＝回滾點(稽核修正版PR#1已合併)。sysops 管家bot不建（Ed 12-02否；維護維持default純腳本cron）。D碟大資料層：池正典/mnt/d/h-data/pools＋task-data-mirror、對話狀態每日04:10快照→D、週一09:00 h-data-backup-reminder请Ed備D。；PR不累積守則(Ed 12-13)：未合併PR不得累積達2個，須待Ed合併完成後才能啟動需開PR的新工作。
§
Ed規則(11-11):每日首次對話及關機前 date 查日期時間。
§
任務housedb(12-06):repo edwei-2021/hermes-housedb(public＝Ed 12-14定全公開；本機 ~/HouseDB/proto)；cron crawl03:00＋digest08:30→TG購買群；種子52（5A∪1127A，PR#15）回填中；細則skill housedb-pipeline
§
教訓(升版): setup-hermes.sh --runtime-only 會清非Hermes依賴(playwright)+瀏覽器build錯位→升版後必驗playwright+chromium launch、補裝+smoke重跑；上游補丁每升版必重打(~/TaskUpdate1210/)。
§
加密策略版庫(12-11): repo edwei-2021/hermes-crypto-strategy(private、tag=版號)；細則＋cron ID＋雙軌定案全在 skill crypto-market-monitor；範圍BTC-only；12-17 Ed令暫停（全停、週日資料刷留跑）待resume（N*汰換閘已成熟）。
§
housedb 坑：回填腳本以HB_PY釘死python；DB在D碟，查詢必帶busy_timeout。
§
教訓(12-13/12-17):開工前以最新用戶訊息＋任務目錄/腳檔mtime重新錨定（壓縮摘要[進行中]會劫持舊任務）；**收尾門檻=CI終態非「已push」**——push後必輪詢到 run success/failure 才算交付段完成、才能回報（報告附run id；12-17 3.13 runner兩度假卡40min，不主動查就漏）。
§
分層重建：五層本體完成（12-21）：L0＝egressd、L1 datacore main=7f4795e、L2+L3 opscore CLOSED、L4＝core；工作樹~/Rebuild202612/；SPEC§13/14/15=送審正典；L0_DIAG_PIN釘04ffbb0有效。教訓：收編逐字＋pin=push頭＋CI查collected行＋失敗≠零筆空≠合法ID；CI分層job有依賴界→新測按job安置，本地全綠≠CI綠；browser job有E1–E10發布閘，新browser測要改閘或放unit層假件；**git add -A禁絕**→逐檔add。G2′灰度常態：bsinyi unit:page＋L4雙閘∕policy f3ab57e5；對帳cron 4eab690c55e8 15:00→TG Home；回滾＝切回unit:request；子資源攔除已上線；生效重啟慣例＝drain閘＋cron
§
記憶看門狗 mem_fresh_watch(boot_status尾): 任務條目一週無動開機問留/刪，留→ack30天；drvfs禁walk；無事項靜默。
§
Ed令（12-21）：重建L0–L6＋P0–P9**自動往下執行**（含換軌）、每步保rollback點（tag∕PR合併＝回滾點）；改動大∕同問題修3次不收斂→提請外部專家查核。Ed准（12-22）：房地產任務只走新軌（L0–L6∕P0–P9）即可全部恢復；舊軌一律不 resume（pause＝回滾點）；細則RESUME-20261222.md。：單日495筆被標事故；單IP安全線250/日、熔斷6→12→24→48h到頂人工；core fuse售150租80（fbda665）。PR#22-25已部署；檢討 cron 2ebd4bc0e58a 12-29 15:00；UA真兇＝裸UA、探測必三同；Float IP生效。591真人化PR#30已併（main 9c6bf5d）。Float IP 12-28夜黑洞解除（雙站200實頁）；手機12-28晨台南售220頁完成入庫。分軌（Ed12-28）：本機＝台北主＋信義、手機＝台南591輔（零重疊）。出口單線事實（Ed 12-30 定調、我屢混淆）：本機唯一實體出口＝FloatIP1（開機撥號），固定 IP 已不用（實測 118.166.102.247）；egress #27 dynamic出口制（Ed 12-30併 main 6aedf9c、policy_hash 466fe53f上線）：依實際IP立帳350/日/IP、被標終身收250、重撥開新帳、未宣告落@local；fb064f1ee412活躍；403/429/timeout源一律真人軌（Ed 12-30）。FloatIP1重撥制見 floatip-redial skill（憑證純值檔600、開機unit、6h冷卻）；細則RESUME-20261222/1225.md；egress B案(桶×出口各自250不共計不連坐、雙出口同時403∕429＝特警示、手機獨立)12-28已併f18b4e1上線；core #25已併：403∕429∕熔斷拒發見一次即全停（Ed 12-28）。
§
Ed把我的LINE加入公共社群：只聊天不接長任務、長活走DM、只回有@我的訊息。Ed令(12-24)：新群加我須先報Ed同意才交流，獲准群交流記錄文字檔→~/LineGroups/。
§
LINE群C641b4169fd277bf4f1267290998b6a42＝新創交流群：Ed 12-25移出（現零在籍群）；再入組須僅at∕零工具∕通知禁投群。
§
UA鐵令(Ed 12-28升格)：外連禁省略任何Chrome都有的header(UA∕Accept∕Accept-Language∕Sec-Fetch全套)、要像真人真瀏覽器看不出是agent；裸UA=事故；守門ua_guard_scan cron 9d04b4203273；信義200空殼＝指紋嫌疑
§
GitHub 外連鐵則（12-29 雙機實測）：python urllib/http.client→api.github.com contents 一律 404（同機 curl/git 200）；設備↔GitHub 一律 git 傳輸＋credential store --file。驗收必用與上機相同客戶端。
§
電郵鐵律(Ed 12-29、絕無例外)：twsac.assistant@twsac.org 未經Ed同意禁發信∕回信；Ed下令發信時，即使未指定，一律 CC jean.cheng@twsac.org＋BCC ed.wei.2021@gmail.com。
§
TG 群購買物品及房地產諮詢=-1004465846558；「珈珈 Hermes 用」=-1003948519228；投資理財／財務群=-1004346540275；「加密貨幣投資」=-1005640616257（Ed 12-07：所有crypto相關活動一律此群—監控/摘要/鏈上/組合；BTC/ETH only）。白名單=Ed＋珈珈魏 8639944567；「政府計劃」=-1005856851618（Ed 12-12定：計劃審查群）；「名片及聯絡人」=-1005646990252（Ed 12-26建→contacts profile 專責，route已設、SOUL待Ed cp＋重啟gateway生效）。
§
Ed任務登記（細則全文=~/.hermes/data/task-registry-full.md＋各skill）：任務3正常售房屋/地（591＋信義雙源，skill tw-property-listing-scan/tw-auction-property-scan；管線~/Task3；3A/3B/3C產出→~/HousePurchase）。任務1二手機車⚠暫停待Ed通知。5A=t5a-playbook。1127A cron d93426b03c31 每3日14:00（中心25.056948,121.540387；1km口徑；12-06資料層轉housedb，skill housedb-pipeline）。法拍看門狗1108A/B/C＋auc5a cron 12:30/19:30→TG群；拍定/承受須問Ed是否停追；正典=profiles/watchdog/scripts/（wd_*.sh叫同名py），default/scripts 5份 watch_*.py 孤兒檔勿改（12-14教訓）。教訓：pause/resume必即時落帳；追查先查 agent.log＋自身session，禁推定使用者動手（12-16誤歸因）。任務當天不重做。系統層→sysops profile（排程正典=profiles/sysops/scripts/，default舊腳本凍結）；Ed規則(12-26)：WSL 02:00–10:00關機窗禁排定時任務，新建/改排一律避開（改10:30後或2:00前）。多Bot：default=房地產dispatcher＋手動；scanner/watchdog/reporter/rewriter/sysops/contacts；reviewer(~/ProjectReview/reviews)；衛星禁持TG token；投递=local＋tgwrap.sh；profile_routes對default共用群無效。
§
memory tool 坑：remove＝整條刪；刪句中片語必用 patch 重寫全條。
§
Ed鐵律(12-31)：抓到的網頁資訊必完整儲存且可查詢＝抓取雙存（raw原文層＋payload全欄直通），禁只留選定欄；新軌L0–L7同。**額度閘Ed可覆寫：只告知不得擋**（超線易被標→熔斷換IP）。1231B＝housedb→L1三案待准~/Task1231B/；1231A 01-01止損，重啟＝~/Task1231A/RESUME-20270101.md（SOP：PR併URLfix→重撥→補抓→交報告）。