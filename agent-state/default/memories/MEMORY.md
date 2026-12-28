LINE bot token 在 default profile secrets 檔根目錄（systemd 看不到 exports）。
§
無 image-gen；PIL 可用；無 CJK 字型→產圖只用英文。hermes send 附件僅 TG；LINE 不支援附件→檔送TG＋文字通知。
§
LINE 群組 C3201eb06f757ac043500590b43cb4ddd=購物/房地產研究室（唯一人類Ed；agent名H）。。TG群無回應≠沒接通，驗證用 hermes send -t telegram:-1004465846558。
§
Gateway 自動開機；全量重啟只從 Ed 終端機（優雅 SIGUSR1 defer）。LINE webhook→:8646；診斷 journalctl -u hermes-line-tunnel。
§
通知路由（Ed 12-10 定案）：任務結果→對應LINE（可＋TG雙投）；cron/系統/管理→只TG Home；sysops管家只發 TG Home DM 6492216968、禁進房地產群 -1004465846558；tgwrap 泄漏源已修（預設=DM）；scanner/watchdog tgwrap 預設群ID屬正用勿動；系統類在 sysops profile（12-06）。
§
遮罩層把檔內 `XXX_TOKEN=值` 改寫成 ***→密鑰先寫純值檔再引用，驗證只用 len/sha。
§
資料>30MB→/mnt/d/h-data。
§
Ed 優先規則：新請求>排程；可提早/暫停讓路，成本高先告知等多久。
§
Ed 要求(10-29)：上下文壓縮前先告知＋預估時間。
§
Ed 規則(10-31,11-02修)：每任務在 ~ 自建子目錄存檔案（掃描產出即同步任務目錄）；任務四=~/Task4。scratch TTL 72h 非持久；安裝在 ~/.hermes/hermes-agent（補丁已重打）；webapp 開法=webapp_open.sh
§
TG 群購買物品及房地產諮詢=-1004465846558；「珈珈 Hermes 用」=-1003948519228；投資理財／財務群=-1004346540275（Ed 11-28建→invest）；「加密貨幣投資」=-1005640616257（Ed 12-07：所有crypto相關活動/任務一律在此群做——監控到價提醒、日/週摘要、幣研究鏈上、組合追蹤；範圍只限BTC/ETH）。1206A已遷default；舊invest已刪。白名單=Ed＋珈珈魏 8639944567；「政府計劃」=-1005856851618（Ed 12-12定：project review 計劃審查群）；「名片及聯絡人」=-1005646990252（Ed 12-26建→contacts profile 專責，route已設、SOUL待Ed cp＋重啟gateway生效）。
§
執行賬：runlog.sh <任務名> start/end →data/runlog.jsonl；來路不明檔查 runlog＋sessions.json。
§
教訓:座標必向外驗證——改投影公式PROJ往復（door_geo,11-13修）＋「以某地址為中心」類開工前OSM Overpass addr節點＋實價geocode＋掛牌pin三源定錨，兩源差>100m停（例11-21合江街偏~650m，見1127A）。
§
資料池保存政策（Ed 11-04）：池只准更新禁刪；僅(1)過大(2)超一個月沒用到可「詢問Ed」後刪；任何session不得自行刪池。任務動工前先查 ~/.hermes/data/pool_registry.json 新鮮度閘，STALE 覆核後才可引用（Ed 11-14「一律用最新資料」）；每月看門狗 ur-lvr-pool-fresh-watch（1日09:00→TG Home）。
§
PDF僅 toolchain python；heredoc 被擋→寫 .py 執行。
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
Ed任務登記（細則全文=~/.hermes/data/task-registry-full.md＋各skill）：任務3正常售房屋/地（591＋信義雙源、手動跑；skill tw-property-listing-scan/tw-auction-property-scan；管線~/Task3；信義scanner舊軌凍結；3A/3B/3C產出→~/HousePurchase）。任務1二手機車⚠暫停待Ed通知5A=t5a-playbook。1127A cron d93426b03c31 每3日14:00（中心25.056948,121.540387；11-28起1km口徑：公寓2-4樓≥15坪售/≤10坪套房租/車位；12-06資料層轉housedb，skill housedb-pipeline）。法拍看門狗1108A/B/C＋auc5a cron 12:30/19:30→TG群（1114D已刪）；拍定/承受須問Ed是否停追；**正典=profiles/watchdog/scripts/（wd_*.sh叫同名py）**，default/scripts 5份 watch_*.py 孤兒檔勿改（12-14改錯份教訓）。1114D已依Ed令刪(12-22)。**教訓：pause/resume 必即時落帳；追查先查 agent.log＋自身 session，禁推定使用者動手（12-16 我誤歸因 Ed）。**任務當天不重做(10-27)。系統層(12-06拆出)→sysops profile：1206B 01:00關機提醒(Ed決定關否；常駐守門12-07取消→停工時機由Ed主動告知)、狀態備份PR制、LINE通道看門狗、strata用量、快照/備份提醒；其排程正典=profiles/sysops/scripts/，default舊腳本凍結；**Ed規則(12-26)：WSL本機02:00後～10:00前必關機——關機窗禁止排定時任務，新建/改排一律避開（原則改10:30後或2:00前）；既有違規12-26已全移出**。多Bot：default=房地產dispatcher＋手動；scanner/watchdog/reporter/invest/rewriter/sysops/contacts；reviewer(研究計畫審查bot，~/ProjectReview/reviews)；衛星禁持TG token；投递=local＋tgwrap.sh；profile_routes對default共用群無效。
§
教訓（升版）：Hermes 依賴 pm 自管（tools store ~/.hermes/tools、uv 內建；env venv 無 pip→uv pip install --python <venv>/bin/python3）；升版 `bash setup-hermes.sh --runtime-only` 會清掉非 Hermes 依賴（如 playwright）＋瀏覽器 build 錯位→升版後必驗 import playwright＋chromium launch、補裝＋smoke 重跑。上游寫死24補丁每升版必重打（重打腳本~/TaskUpdate1210/）。
§
加密策略版庫(12-11): repo edwei-2021/hermes-crypto-strategy(private、tag=版號)；細則＋cron ID＋雙軌定案全在 skill crypto-market-monitor；範圍BTC-only；12-17 00:17 Ed令暫停（推播＋日報＋外掃停、週日資料刷留跑）待resume（N*汰換閘已成熟）。
§
housedb 坑：①回填腳本（~/.hermes/scripts/）裸python3隨PATH飄移→已加HB_PY釘死；②DB在D碟，爬蟲重寫時唯讀查詢會被鎖數十秒→查詢必帶busy_timeout。
§
教訓(12-13/12-17):開工前以最新用戶訊息＋任務目錄/腳檔mtime重新錨定（壓縮摘要[進行中]會劫持舊任務）；**收尾門檻=CI終態非「已push」**——push後必輪詢到 run success/failure 才算交付段完成、才能回報（報告附run id；12-17 3.13 runner兩度假卡40min，不主動查就漏）。
§
分層重建：五層本體完成（12-21）：L0＝egressd、L1 datacore main=7f4795e、L2+L3 opscore CLOSED、L4＝core；工作樹~/Rebuild202612/；SPEC§13/14/15=送審正典；L0_DIAG_PIN釘04ffbb0有效。教訓：收編逐字＋pin=push頭＋CI查collected行＋失敗≠零筆空≠合法ID；CI分層job有依賴界→新測按job安置，本地全綠≠CI綠；browser job有E1–E10發布閘，新browser測要改閘或放unit層假件；**git add -A禁絕**→逐檔add。G2′灰度常態：bsinyi unit:page＋L4雙閘∕policy f3ab57e5；對帳cron 4eab690c55e8 15:00→TG Home；回滾＝切回unit:request；子資源攔除已上線；生效重啟慣例＝drain閘＋cron
§
記憶新鮮度看門狗 mem_fresh_watch.py（boot_status.sh尾）：任務條目一週無動開機問留/刪，留→ack30天；D碟housedb頂層為證據（drvfs禁walk）；規則教訓永不問；無事項靜默。
§
Ed令（12-21）：重建L0–L6＋P0–P9**自動往下執行**（含換軌）、每步保rollback點（tag∕PR合併＝回滾點）；改動大∕同問題修3次不收斂→提請外部專家查核。Ed准（12-22）：房地產任務只走新軌（L0–L6∕P0–P9）即可全部恢復；舊軌一律不 resume（pause＝回滾點）；細則RESUME-20261222.md。：單日495筆被標事故；單IP安全線250/日、熔斷6→12→24→48h到頂人工；core fuse售150租80（fbda665）。PR#22-25已部署（core 62dedcf、egressd fe3c0b21）；檢討 cron 2ebd4bc0e58a 12-29 15:00；UA真兇＝裸UA、探測必三同；Float IP生效。12-28晚：591真人化PR#30已併（main 9c6bf5d、humanize.py：開場網頁＋lognormal停留＋穿插詳情＋長休＋指紋日輪替；human=None＝舊態）。Float IP遭591∕信義雙站黑洞（真瀏覽器同死＝IP層非指紋），探測等復活；手機12-28晨台南售220頁完成、入庫正常（t03_591phone 15,334筆）。分軌（Ed12-28）：本機＝台北主＋信義、手機＝台南591輔（零重疊）；watchdog fb064f1ee412自paused，再現403/429人工resume退回手機主；細則RESUME-20261222/1225.md；egress B案(桶×出口各自250不共計不連坐、雙出口同時403∕429＝特警示、手機獨立)12-28已併f18b4e1上線；core #25已併：403∕429∕熔斷拒發見一次即全停（Ed 12-28）。
§
Ed把我的LINE加入公共社群：只聊天不接長任務、長活走DM、只回有@我的訊息。Ed令(12-24)：新群加我須先報Ed同意才交流，獲准群交流記錄文字檔→~/LineGroups/。
§
LINE群C641b4169fd277bf4f1267290998b6a42＝新創交流群：Ed 12-25移出（現零在籍群）；再入組須僅at∕零工具∕通知禁投群。
§
UA鐵令(Ed 12-28升格)：外連禁省略任何Chrome都有的header(UA∕Accept∕Accept-Language∕Sec-Fetch全套)、要像真人真瀏覽器看不出是agent；裸UA=事故；守門ua_guard_scan cron 9d04b4203273；信義200空殼＝指紋嫌疑