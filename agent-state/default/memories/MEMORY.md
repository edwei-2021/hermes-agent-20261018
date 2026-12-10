LINE bot secrets 在 default profile secrets 檔（systemd 看不到 exports）。
§
無 image-gen；PIL 可用；無 CJK 字型→產圖只用英文。hermes send 附件僅 TG；LINE 不支援附件→檔送TG＋文字通知。
§
LINE 群組 C3201eb06f757ac043500590b43cb4ddd = 購物/房地產研究室（唯一人類成員 U509b2abc1ac5a15e89771018ef8d5568＝Ed；agent 名 H）。交付改道註：TG群無回應≠沒接通，驗證用 hermes send -t telegram:-1004465846558（比價清單 purchase-compare.json）。
§
Gateway 自動開機；全量重啟只從 Ed 終端機（優雅 SIGUSR1 defer）。LINE webhook→:8646；診斷 journalctl -u hermes-line-tunnel。
§
通知路由（Ed 11-01）：任務結果→對應LINE（可＋TG雙投）；cron/系統/管理→只TG Home。sysops 管家類只發 TG Home DM 6492216968，禁進房地產群 -1004465846558。**根因正典（12-09 二修定案）**：真正泄漏源=profiles/sysops/scripts/tgwrap.sh 預設 target=房地產群（11-23 遺留）繞過 deliver 直接 hermes send——已改預設=DM 6492216968，五支 sysops 常駐腳本一次全修；scanner/watchdog 的 tgwrap 預設群ID屬正用勿動；jobs.json deliver 欄亦已全 DM。系統類已遷 sysops profile（12-06）。
§
遮罩層把檔內 `XXX_TOKEN=值`、`XXX_SECRET=值` 改寫成 ***（write_file/patch/sed 都中）→密鑰先寫純值檔再引用，驗證只用 len/sha。
§
資料>30MB→/mnt/d/h-data。
§
Ed 優先規則：新請求>排程；排程可提早跑、可暫停讓路；暫停成本高的先告知需等多久。
§
Ed 要求(10-29)：上下文壓縮前先告知＋預估時間。
§
Ed 規則(10-31,11-02修)：每任務在 ~ 自建子目錄存檔案（掃描產出即同步任務目錄）；任務四=~/Task4。scratch TTL 72h 非持久；安裝在 ~/.hermes/hermes-agent（補丁已重打）；webapp 開法=webapp_open.sh
§
共同任務目錄：~/共同任務A（fab_bounds 界域正典，3b_run 讀此路徑）＋~/CommonTasks（僅README）。
§
TG 群「購買物品及房地產諮詢」=-1004465846558（bot 需群管理員）；「珈珈 Hermes 用」=-1003948519228；投資理財／財務群=-1004346540275（Ed 11-28建→invest）；「加密貨幣投資」=-1005640616257（Ed 12-07：所有crypto相關活動/任務一律在此群做——監控到價提醒、日/週摘要、幣研究鏈上、組合追蹤；範圍只限BTC/ETH）。1206A-crypto-5m已遷default（job 5ebf1de2c9b2，script shim ~/.hermes/scripts/crypto_report.py→正典腳本/狀態仍在invest/macro；satellite無TG token、投遞需default原生）；舊invest job已刪。白名單=Ed＋珈珈魏 8639944567。
§
執行賬：runlog.sh <任務名> start/end →data/runlog.jsonl；來路不明檔查 runlog＋sessions.json。
§
教訓:座標必向外驗證——改投影公式PROJ往復（door_geo,11-13修）＋「以某地址為中心」類開工前OSM Overpass addr節點＋實價geocode＋掛牌pin三源定錨，兩源差>100m停（例11-21合江街e/n偏~650m，真值見1127A）。near詞彙映射等見各 skill。
§
夢時代中心正典=OSM POI (22.5950050,120.3049144)；3km 圓土地行政帶=前鎮・苓雅・鳳山（小港最近3.02km/岡山>4km不入）。lvr租賃正典源=plvr.land.moi.gov.tw DownloadSeason?season=&type=zip&fileName=lvr_landcsv.zip（免登入留3年、分縣市檔，a台北/e高雄/b台中）；租賃池 ~/.hermes/cache/geo_pool/ks_rent.pkl（12季×高雄9區）；腳本 ~/Task3/scripts/tsmc5/；正典原始池＝/mnt/d/h-data/lvr-cache/season/*.zip 12季（e=高雄、_c=租賃、直讀zip）。
§
資料池保存政策（Ed 11-04）：池只准更新禁刪；僅(1)過大(2)超一個月沒用到可「詢問Ed」後刪；任何session不得自行刪池。任務動工前先查 ~/.hermes/data/pool_registry.json 新鮮度閘，STALE 覆核後才可引用（Ed 11-14「一律用最新資料」）；每月看門狗 ur-lvr-pool-fresh-watch（1日09:00→TG Home）。
§
PDF(reportlab/pypdf)僅 toolchain python。heredoc 被擋→寫 .py 檔執行。
§
Ed 規則(11-07)：新任務必先檢驗舊池可否沿用；僅「舊池篩選條件不嚴於新任務」才可沿用，凡舊池經比率/白名單/geo預篩者非族群、禁沿用；不確定一律重掃（3D 級聯漏件＝複用 3A 比率前95預篩池）。
§
Ed 規則(11-07、11-13修)：報告條目編號用永久識別號＝591 完整掛牌代碼（例 20993725，禁流水號 6A-xxx）、實價用內政部案號；流水號制仅留舊報告。
§
開機看門狗 hermes-boot-status→TG Home；systemd PATH缺~/.local/bin須絕對路徑。GitHub(12-01接)：gh=~/.local/bin/gh、帳號edwei-2021。H狀態備份(Ed 12-01)：repo hermes-agent-20261018/agent-state(含tasks/任務目錄)＋cron hermes-home-sync；**所有更新走PR**：sync推agent-state-sync＋sync-* tag開PR、main禁直推、合併＝回滾點(ROLLBACK.md；12-01 Claude稽核修正版 gitleaks主掃/GFS快照/防呆＝PR#1已合併 main=214f1c50fd)。待辦主動問Ed：fine-grained PAT(現=Ed admin device token)、memories進git加密與否。sysops 管家bot不建（Ed 12-02否；維護維持default純腳本cron）。D碟大資料層：池正典/mnt/d/h-data/pools＋task-data-mirror、對話狀態每日04:10快照→D、週一09:00 h-data-backup-reminder请Ed備D。細則skill hermes-state-backup。
§
任務5A：執行前重掃驗池；v6.1口徑正典 ~/Task5/data/t5a/RESUME.md。
§
Ed規則(11-11):每日首次對話及關機前 date 查日期時間。
§
都更115正版池 /mnt/d/h-data/ur-pool/UA115_修訂115第一階段/（ua115_p1_areas.json=32處修訂對照含中山-7建啤段26.93ha;公告PDF掃描檔）。ua_polygons 332=STALE（缺115且部分舊地區已被115廢止），禁單獨含括判定；含括三步=115池+R_progress審議平台+各區計畫圖。看門狗腳本 ~/.hermes/scripts/ur_fresh_watch.sh。
§
任務housedb(12-06):repo edwei-2021/hermes-housedb(私＋~/HouseDB/proto)；DB /mnt/d/h-data/housedb/houses.db；cron crawl03:00＋digest08:30→TG購買群；5A∪1127A聯集種子52(九區全價帶售/套房/車位,PR#15)回填中；細則skill housedb-pipeline
§
Ed任務登記（細則全文=~/.hermes/data/task-registry-full.md＋各skill）：任務3正常售房屋/地（591＋信義雙源、手動跑；skill tw-property-listing-scan/tw-auction-property-scan；管線~/Task3；信義scanner cron sinyi-pool-daily 02:30；3A/3B/3C產出→~/HousePurchase）。任務1二手機車 cron mt07-mt10-daily-scan 18:00 ⚠11-03暫停待Ed通知resume。5A=t5a-playbook。1127A cron d93426b03c31 每3日14:00（中心25.056948,121.540387；11-28起1km口徑：公寓2-4樓≥15坪售/≤10坪套房租/車位；12-06資料層轉housedb，skill housedb-pipeline）。法拍看門狗1108A/B/C watch_165110/048892/jin90 cron 12:30/19:30→TG群，拍定/承受須問Ed是否停追（watchdog/scripts）。1114D listing-watch-1114d 09:20（591 21123431/21099548春暉新世界，至賣出、僅變更）。規則：任務當天做過一次即不重做(10-27)。系統層(12-06拆出)→sysops profile：1206B 01:00關機提醒(Ed決定關否；常駐守門12-07取消→停工時機由Ed主動告知)、狀態備份PR制、LINE通道看門狗、strata用量、快照/備份提醒；其排程正典=profiles/sysops/scripts/，default舊腳本凍結；Ed規則工作排程結束尽量0:30前。多Bot：default=房地產dispatcher＋手動；scanner/watchdog/reporter/invest/rewriter/sysops；衛星禁持TG token；投递=local＋tgwrap.sh；profile_routes對default共用群無效。
§
Hermes 依賴非 uv/.venv：pm 自管（tools store ~/.hermes/tools、uv 內建），升版後依賴重建跑 `bash setup-hermes.sh --runtime-only`；系統無 uv。12-10 升 v1.0.0(2e0157dd) 已 checkout＋補丁重打（SCRATCH_MAX_IDLE_HOURS env 化 1 行，上游仍寫死 24 必重打，備份 ~/TaskUpdate1210/），唯餘 gateway 重啟(Ed 終端機)＋smoke test 未完；PR#9 待併。