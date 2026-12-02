Subagent transcripts：~/.hermes/cache/delegation/live/<id>/。
§
LINE bot: secrets 在 default profile secrets 檔（systemd 看不到 shell exports）。
§
無 image-gen；PIL 可用；無 CJK 字型→產圖只用英文。hermes send 附件僅 TG；LINE 不支援附件→檔送TG＋文字通知。
§
LINE 群組 C3201eb06f757ac043500590b43cb4ddd = 購物/房地產研究室（唯一人類成員 U509b2abc1ac5a15e89771018ef8d5568＝Ed；agent 名 H）。2026-11-03 起任務交付改道：注意：TG群bot無回應≠沒接通（群內/start ping被gateway忽略）；驗證用 hermes send -t telegram:-1004465846558。比價清單 ~/.hermes/data/purchase-compare.json。
§
Ed 的持續任務登記（群組見上條）：任務3=正常銷售房屋/土地（非法拍；591唯一全量來源；手動跑不排程；門牌定位庫正典見 tw-auction-property-scan skill＋/mnt/d/h-data/geo/door.db。任務1=二手 MT-07/MT-10/MT-03(≤10萬)＋BMW S1000R/S1000XR(≤25萬)（cron mt07-mt10-daily-scan 18:00，清單 ~/.hermes/data/purchase-compare.json）。⚠任務一11-03暫停，Ed通知才resume。。Ed 規則(10-27)：任務當天做過一次即不重做，個別要求由主對話手動跑。任務3A(11-01 v3): 坪數正典＝591詳情頁hid_area權狀坪數（列表頁是使用坪、禁用于單價/比率；下架件標註）；每市两档(台积电近距／获利空间分开)、纯文字txt禁markdown禁表格、实价附案号+lvr检索、出租附591连结 → ~/HousePurchase/任務3A-市-类别-日期.txt; B组分两类 BS-套房(1房)/BC-两房以上; 正典脚本 report3a_v3.py；嘉義縣市(11-02)合併版 cy3a/*_cy.py：B組台積電範圍=fab_bounds AP7中心為圓心半徑3km圓、距離=至中心(Ed 11-03修訂,四角框/邊界距作廢)、591嘉義掛零出租用lvr租賃、實價同型<3件跨鄉區補足。任務3C(11-04定案): 591土地正常銷售×3A條件，≤1500萬、排持分；兩類(建地B／農林漁牧其他O)分開；無出租欄只有實價對照。鏈 c3/pre3c(池+區centroid預篩11km+A預選80/市)→fetch3c(詳情頁hid_area/段/使用分區/座標)→near3c(同段同使用類別近3年,<3不列比率;詞彙映射SIDE_MAP)→report3c(純txt禁表格)→~/HousePurchase/任務3C-市-{獲利空間|台積電近距}-日期.txt；A=比率最低前30、B=fab中心3km圓全部(標距+廠名)。土地掃描正典=land.591.com.tw/list?region&kind=11&type=2&page=N（SSR、非BFF firstRow）。管線在 ~/Task3/scripts/c3/。信義雙源(Ed 11-19)：掃描正典=scripts/sinyi/run_city.sh→data/sinyi/*.jsonl，已接 select3a（SY-代號/標Ⓢ）＋report3c（土地附錄）；委外=scanner cron sinyi-pool-daily 02:30 no_agent 讀 cities.txt 增量更新。任務3B(11-02): 法拍×台積電/獲利空間，輸入=任務2清單；比率分母正典（Ed 11-03二修）＝附近同型實價（房2km同建物形態、地同段同使用類別；行政區中位禁用），鏈 parse→typ→run→near→extra→report＋前置 geonear 建 geo_pool→~/HousePurchase/任務3B-市×市-法拍類-{台積電近距|台積電周邊|獲利空間}-日期.txt；土地段號無法定位改用鄰園區行政區清單不標距離；折價比率門檻房屋0.15/土地0.25以下排除假折價、檔尾統計；台積電近距=廠區中心3km圓(11-03修訂)。任務3A口径定案(Ed 11-04)：細則見 select3a/report3a 腳本與 skill。法拍屋每日掃見scanloop skill。多Bot(11-18)：default(顯示名=房地產,Ed 11-23改,id仍default)=dispatcher＋手動任務、scanner掃描、watchdog看門狗、reporter報告、invest理財投資(11-23新建空白profile)、rewriter繁中改寫(口語用/文件用雙模式;詞庫tw-writing/speak-human-tw;作者聲音優先於規範)（reporter=3A/3B/3C/5A手動觸發）；profile記憶快照制不同步；衛星profile禁持TG token（duplicate_credential=fatal）；投递正解=deliver local＋tgwrap.sh（stdout經hermes send用default憑證，已改6支）；profile_routes對共用default聊天無效（指名衛星搶inbound）；auction-daily-scan恢復同法；備份env_1122：逐市 auction_city_run.sh 出四檔到 ~/purchase/（每區總價/每坪×點交前10，當日已做市跳過，四檔絕不 MEDIA:附件）；細則與來源見 tw-auction-property-scan skill。法拍看門狗四支（正典腳本＝profiles/watchdog/scripts/；cron 12:30/19:30、僅變更發TG群-1004465846558、基線存 ~/TaskTaipei/data/）：1108A=水源路153之1(北院165110)watch_165110.py；1108B(11-10)=新生南路一段140巷9號1樓(北院115司執048892)watch_048892.py；1108C(11-10)=民權東路二段135巷20弄4號1樓(115北金職二90金拍・不點交有增建)watch_jin90.py。任務1127A(11-27)每3日14:00 cron d93426b03c31 no_agent kick_1127a.sh→pipeline1127a.sh→hermes send TG群+txt，中心25.056948,121.540387；11-28起報告口徑＝1km：公寓≥15坪且2-4樓售＋≤10坪套房租＋車位（12-01售車位第三節、12-02租車位第四節三類坡平/機械/平面但入口機械 park_class；池仍掃3km、報告層過濾，Ed 11-28「記得1公里內套房租金」）；591 BFF detail正典＝頂層ware/location≤3執行緒；車位出租細節見README＋skill。拍定/承受告警須問 Ed 是否停追。1114D listing-watch-1114d（每日09:20，591 21123431/21099548 春暉新世界，追蹤至賣出、僅變更通知）。
§
Gateway 自動開機；全量重啟只從 Ed 終端機（優雅=SIGUSR1 會 defer 至對話結束）。LINE webhook→隧道 :8646；診斷 journalctl -u hermes-line-tunnel。
§
line-watchdog-telegram 每30分告警（TG Home）。Ed(11-01)：任務結果→對應LINE（可＋TG雙投）；cron/系統/管理→只TG Home。
§
遮罩層把命令/檔內 `XXX_TOKEN=值`、`XXX_SECRET=值` 改寫成 ***（write_file/patch/terminal sed 都會中）→密鑰先寫成純值檔再引用，驗證只用 len/sha 輸出。
§
資料/模型>30MB→/mnt/d/h-data（裝 package 除外）。
§
Ed 優先規則：新請求優先於排程；排程任務可提早跑、可暫停讓路；暫停成本高的任務→告知需等多久而非直接中斷。
§
Ed 要求(10-29)：上下文壓縮前先告知＋預估時間。
§
Ed 規則(10-31,11-02修)：每任務在 ~ 自建子目錄存檔案（掃描產出即同步任務目錄）；任務四=~/Task4。scratch TTL 72h 非持久；安裝在 ~/.hermes/hermes-agent（補丁已重打）；webapp 開法=webapp_open.sh
§
共同任務目錄：~/共同任務A（fab_bounds 界域正典，3b_run 讀此路徑）＋~/CommonTasks（僅README）。
§
TG 群「購買物品及房地產諮詢」=-1004465846558（bot 需群管理員）；「珈珈 Hermes 用」=-1003948519228；投資理財／財務群=-1004346540275（Ed 11-28建→invest）。白名單=Ed＋珈珈魏 8639944567。
§
執行賬：每任務 ~/.hermes/scripts/runlog.sh <任務名> start/end →data/runlog.jsonl；來路不明檔查 runlog＋sessions.json。
§
教訓:座標必向外驗證——改投影公式PROJ往復（door_geo,11-13修）＋「以某地址為中心」類開工前OSM Overpass addr節點＋實價geocode＋掛牌pin三源定錨，兩源差>100m停（tpe_door_202611.csv中山區合江街e/n偏~650m,55巷31號真值25.056948,121.540387,11-21 Ed糾正）。near詞彙映射等見各 skill。
§
夢時代中心正典=OSM POI (22.5950050,120.3049144)；3km 圓土地行政帶=前鎮・苓雅・鳳山（小港最近3.02km/岡山>4km不入）。lvr租賃正典源=plvr.land.moi.gov.tw DownloadSeason?season=&type=zip&fileName=lvr_landcsv.zip（免登入・僅留3年・分縣市檔無縣市欄，a台北/e高雄/b台中等）；租賃池 ~/.hermes/cache/geo_pool/ks_rent.pkl（12季×高雄9行政區、33,272筆 DoorDB 門牌級）；腳本 ~/Task3/scripts/tsmc5/；正典原始池＝/mnt/d/h-data/lvr-cache/season/*.zip 12季（e=高雄、_c=租賃、直讀zip）。
§
資料池保存政策（Ed 11-04）：池只准更新禁刪；僅(1)過大(2)超一個月沒用到可「詢問Ed」後刪；任何session不得自行刪池。任務動工前先查 ~/.hermes/data/pool_registry.json 新鮮度閘，STALE 覆核後才可引用（Ed 11-14「一律用最新資料」）；每月看門狗 ur-lvr-pool-fresh-watch（1日09:00→TG Home）。
§
PDF(reportlab/pypdf)僅 toolchain python。heredoc 被擋→寫 .py 檔執行。
§
Ed 規則(11-07)：新任務必先檢驗舊池可否沿用；僅「舊池篩選條件不嚴於新任務」才可沿用，凡舊池經比率/白名單/geo預篩者非族群、禁沿用；不確定一律重掃（3D 級聯漏件＝複用 3A 比率前95預篩池）。
§
Ed 規則(11-07、11-13修)：報告條目編號用永久識別號＝591 完整掛牌代碼（例 20993725，禁流水號 6A-xxx）、實價用內政部案號；流水號制仅留舊報告。
§
開機看門狗 hermes-boot-status→TG Home；systemd PATH缺~/.local/bin須絕對路徑。GitHub(12-01接)：gh=~/.local/bin/gh、帳號edwei-2021。H狀態備份(Ed 12-01)：repo hermes-agent-20261018/agent-state(含tasks/任務目錄)＋cron hermes-home-sync；**所有更新走PR**：sync推agent-state-sync＋sync-* tag開PR、main禁直推、合併＝回滾點(ROLLBACK.md；12-01 Claude稽核修正版 gitleaks主掃/GFS快照/防呆＝PR#1已合併 main=214f1c50fd)。待辦**之後要主動問Ed**：H改fine-grained PAT(現在=Ed admin device token)、memories進git是否要加密。D碟大資料層：池正典/mnt/d/h-data/pools＋task-data-mirror、對話狀態每日04:10快照→D、週一09:00 h-data-backup-reminder请Ed備D。細則skill hermes-state-backup。
§
任務5A：執行前重掃驗池；v6.1口徑正典 ~/Task5/data/t5a/RESUME.md。
§
Ed規則(11-11):每日首次啟動及關機前查日期時間(date)，問候報告才對時。
§
都更115正版池 /mnt/d/h-data/ur-pool/UA115_修訂115第一階段/（ua115_p1_areas.json=32處修訂對照含中山-7建啤段26.93ha;公告PDF掃描檔）。ua_polygons 332=STALE（缺115且部分舊地區已被115廢止），禁單獨含括判定；含括三步=115池+R_progress審議平台+各區計畫圖。看門狗腳本 ~/.hermes/scripts/ur_fresh_watch.sh。