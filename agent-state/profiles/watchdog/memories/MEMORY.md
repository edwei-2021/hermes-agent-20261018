Subagent transcripts: ~/.hermes/cache/delegation/live/<id>/; owner死→child收掉（cron run 擋前台被殺會連帶中斷執行）。
§
LINE bot: secrets 在 default profile secrets 檔（systemd 看不到 shell exports）。持久化: systemd user service hermes-line-tunnel.service（cloudflared quick tunnel→:8646＋自動 re-point webhook）。診斷: journalctl --user -u hermes-line-tunnel。
§
無 image-gen 工具；PIL 可用；無 CJK 字型→產圖只用英文。附件交付：hermes send 僅 TG 支援（as_document＋MEDIA:/path）；LINE 不支援附件→檔送TG＋LINE文字通知。
§
LINE 群組 C3201eb06f757ac043500590b43cb4ddd = 購物/房地產研究室（唯一人類成員 U509b2abc1ac5a15e89771018ef8d5568＝Ed；agent 名 H）。2026-11-03 起任務交付改道（11-04 群升級 supergroup 作廢舊 -5328108646）：注意：TG群bot無回應≠沒接通（群內/start ping被gateway忽略）；驗證用 hermes send -t telegram:-1004465846558。比價清單 ~/.hermes/data/purchase-compare.json。
§
Ed 的持續任務登記（群組見上條）：任務3=正常銷售房屋/土地（非法拍；591唯一全量來源；手動跑不排程；輸出 ~/HousePurchase/正常銷售房屋|土地-市-日期.md，每區總價前10＋單價前10。獲利標的比較報告v3：房屋≤2000萬限大樓/華廈/透天、土地≤1500萬分建地5＋其他土地(農/林/山坡)5分開列；栏含设施距离、租赁实价参考(分租型＋坪数)、5km招租量＋区租赁近12月；輸出 ~/HousePurchase/高雄市-獲利標的-實價登錄比較-日期.md；門牌定位庫正典見 tw-auction-property-scan skill＋/mnt/d/h-data/geo/door.db。任務1=二手 MT-07/MT-10/MT-03(≤10萬)＋BMW S1000R/S1000XR(≤25萬)＋「MT-07 2023年式以後」最便宜5輛比里程（cron mt07-mt10-daily-scan 18:00，清單 ~/.hermes/data/purchase-compare.json）。⚠任務一11-03暫停（job 727476ef3603），Ed通知才resume。。Ed 規則(10-27)：任務當天做過一次即不重做，個別要求由主對話手動跑。任務3A(11-01 v3): 坪數正典＝591詳情頁hid_area權狀坪數（列表頁是使用坪、禁用于單價/比率，fetch_area.py→area3a.json，改坪後利潤排行重排；下架件標註）；每市两档(台积电近距／获利空间分开)、纯文字txt禁markdown禁表格、实价附案号+lvr检索、出租附591连结 → ~/HousePurchase/任務3A-市-类别-日期.txt; B组分两类 BS-套房(1房)/BC-两房以上; 正典脚本 report3a_v3.py；嘉義縣市(11-02)合併版 cy3a/*_cy.py：B組台積電範圍=fab_bounds AP7中心為圓心半徑3km圓、距離=至中心(Ed 11-03修訂,四角框/邊界距作廢)、591嘉義掛零出租用lvr租賃、實價同型<3件跨鄉區補足。任務3C(11-04定案): 591土地正常銷售×3A條件，≤1500萬、排持分；兩類(建地B／農林漁牧其他O)分開；無出租欄只有實價對照。鏈 c3/pre3c(池+區centroid預篩11km+A預選80/市)→fetch3c(詳情頁hid_area/段/使用分區/座標)→near3c(同段同使用類別近3年,<3不列比率;詞彙映射SIDE_MAP)→report3c(純txt禁表格)→~/HousePurchase/任務3C-市-{獲利空間|台積電近距}-日期.txt；A=比率最低前30、B=fab中心3km圓全部(標距+廠名)。土地掃描正典=land.591.com.tw/list?region&kind=11&type=2&page=N（SSR、非BFF firstRow）。管線在 ~/Task3/scripts/c3/。任務3B(11-02): 法拍×台積電/獲利空間，輸入=任務2清單；比率分母正典（Ed 11-03二修）＝附近同型實價（房2km同建物形態、地同段同使用類別；行政區中位禁用），鏈 parse→typ→run→near→extra→report＋前置 geonear 建 geo_pool→~/HousePurchase/任務3B-市×市-法拍類-{台積電近距|台積電周邊|獲利空間}-日期.txt；土地段號無法定位改用鄰園區行政區清單不標距離；折價比率門檻房屋0.15/土地0.25以下排除假折價、檔尾統計；台積電近距=廠區中心3km圓(11-03修訂)。任務3A口径定案(Ed 11-04)：見 select3a/report3a 腳本與 skill（比率分母=3B geonear、km≤3.5+fab_bounds终濾、BFF firstRow offset）。法拍屋（cron auction-daily-scan→scanner profile job 5ed9fa594909，11-18遷移測試跑通：5市20檔＋TG投遞ok；教訓：profile cron 投遞需該 profile 自身 .env 有平台憑證（TG token 已補，僅發送、scanner禁跑自己gateway）；目前暫停、恢復每晚19:00待Ed確認）：逐市 auction_city_run.sh 出四檔到 ~/purchase/（每區總價/每坪×點交前10，當日已做市跳過，四檔絕不 MEDIA:附件）；細則與來源見 tw-auction-property-scan skill。法拍看門狗三支(cron 12:30/19:30、僅變更發TG群-1004465846558、基線存 ~/TaskTaipei/data/)：1108A=水源路153之1(北院165110)watch_165110.py；1108B(11-10)=新生南路一段140巷9號1樓(北院115司執048892)watch_048892.py；1108C(11-10)=民權東路二段135巷20弄4號1樓(115北金職二90金拍・不點交有增建)watch_jin90.py。拍定/承受告警須問 Ed 是否停追。1114D正常售掛牌看門狗 listing-watch-1114d（每日09:20 watch_1114d.py，591 21123431/21099548 春暉新世界，追蹤至賣出、僅變更通知）。
§
Gateway 自動開機；全量重啟只從 Ed 終端機。11-16 LINE修復：token 11-10被後台重發作廢、webhook遭他人 Vercel bot 搶指；新憑證入 .env、webhook 指回隧道 /line/webhook；驗證 verify_line_1116.sh→line_reload_verify.log。優雅重啟=SIGUSR1（會 defer 至進行中對話結束）。
§
line-watchdog-telegram 每30分告警（TG Home）。Ed(11-01)：任務結果→對應LINE（可＋TG雙投）；cron/系統/管理→只TG Home。
§
遮罩層把命令/檔內 `XXX_TOKEN=值`、`XXX_SECRET=值` 改寫成 ***（write_file/patch/terminal sed 都會中）→密鑰先寫成純值檔再引用，驗證只用 len/sha 輸出。
§
資料/模型>30MB→/mnt/d/h-data，勿home碟（安裝package例外）。
§
Ed 優先規則：新請求優先於排程；排程任務可提早跑、可暫停讓路；暫停成本高的任務→告知需等多久而非直接中斷。
§
Ed 要求(10-29)：上下文壓縮前先告知＋預估時間。
§
Strata 歸因器 cron strata-usage-attribution（每5分）→strata-usage.log；GPU忙但無會話時告警 TG。
§
Ed 規則(10-31,11-02修)：每任務在 ~ 自建子目錄存檔案（scratch 已改 72h 清理但仍非持久——掃描 jsonl 產出即同步到任務目錄，高雄資料 11-02 就因只放 scratch 被清）；任務四=~/Task4。scratch TTL 72h：hermes_constants 讀 env＋.env=72；11-15 更新 v0.23.1 且安裝自 D 槽遷至 ~/.hermes/hermes-agent（補丁已重打、diff 在 ~/hermes-backups）；webapp 開法=雙擊 OneDrive桌面\HermesWebapp.bat 或跑 ~/.hermes/scripts/webapp_open.sh
§
Ed 標準(11-01)：landmark 距離一律用物件實際座標（591詳情頁內嵌lat/lng），禁行政區中心近似。
§
共同任務目錄：~/共同任務A（fab_bounds 界域正典，3b_run 讀此路徑）＋~/CommonTasks（僅README）。
§
TG 群「購買物品及房地產諮詢」=-1004465846558（舊 -5328108646 作廢；bot 需群管理員）；「珈珈 Hermes 用」=-1003948519228。白名單=Ed＋珈珈魏 8639944567；小緯 11-08 移除。
§
執行賬：每任務執行 ~/.hermes/scripts/runlog.sh <任務名> start/end "[備註/產出]"（→data/runlog.jsonl 帶 session key）；來路不明檔查 runlog＋logs/process-results/＋sessions.json。
§
教訓:改投影/座標公式必PROJ往復驗證（door_geo TM2漏子午弧係數→系統性偏移,11-13修;11-13前座標距離/圓結果重跑）。near類比兩側詞彙映射、centroid節流等細節見各 skill。
§
夢時代中心正典=OSM POI (22.5950050,120.3049144)（教訓：POI 圓心必 OSM 核對）；3km 圓土地行政帶=前鎮・苓雅・鳳山（門牌庫驗證，小港最近3.02km/岡山>4km 不入）。。lvr租賃正典源=plvr.land.moi.gov.tw DownloadSeason?season=&type=zip&fileName=lvr_landcsv.zip（免登入・僅留3年・分縣市檔無縣市欄，字母 a台北/b台中/d台南/e高雄/f新北/h桃園）；租賃池 ~/.hermes/cache/geo_pool/ks_rent.pkl（12季×高雄9行政區、33,272筆 DoorDB 門牌級）；腳本 ~/Task3/scripts/tsmc5/（rent_ks_lvr2 建池、pdf_meng_land2 報告）；正典原始池＝/mnt/d/h-data/lvr-cache/season/*.zip 12季112S4~115S3（租賃+買賣同zip、e=高雄、_c=租賃、ext/空屬正常腳本直讀zip；v2.json 已失不重建；MOI留3年、zip遺失不可復）。
§
資料池保存政策（Ed 11-04）：池只准更新禁刪；僅(1)過大(2)超一個月沒用到可「詢問Ed」後刪；任何session不得自行刪池。任務動工前先查 ~/.hermes/data/pool_registry.json 新鮮度閘，STALE 覆核後才可引用（Ed 11-14「一律用最新資料」）；每月看門狗 ur-lvr-pool-fresh-watch（1日09:00→TG Home）。
§
PDF(reportlab/pypdf)僅 toolchain python；系統 python3 缺件。heredoc 被擋→寫 .py 檔執行。
§
Ed 規則(11-07)：新任務必先檢驗舊池可否沿用；僅「舊池篩選條件不嚴於新任務」才可沿用，凡舊池經比率/白名單/geo預篩者非族群、禁沿用；不確定一律重掃（3D 級聯漏件＝複用 3A 比率前95預篩池）。
§
Ed 規則(11-07、11-13修)：報告條目編號用永久識別號＝591 完整掛牌代碼（例 20993725，禁流水號 6A-xxx）、實價用內政部案號；流水號制仅留舊報告。剔除號不重發、新標的接歷史最大號（仅流水號時代）。
§
開機看門狗（11-08/11-10修）：user unit hermes-boot-status→boot_status.sh 里程碑時間軸發 TG Home；systemd PATH 缺 ~/.local/bin 須絕對路徑。
§
任務5A：執行前重掃驗池新鮮（雙向diff）；v6.1口徑(Ed 11-12)正典 ~/Task5/data/t5a/RESUME.md；細節 session_search 任務5A。
§
Ed規則(11-11):每日首次啟動及關機前查日期時間(date)，問候報告才對時。
§
都更115正版池 /mnt/d/h-data/ur-pool/UA115_修訂115第一階段/（ua115_p1_areas.json=32處修訂對照含中山-7建啤段26.93ha;公告PDF掃描檔）。ua_polygons 332=STALE（缺115且部分舊地區已被115廢止），禁單獨含括判定；含括三步=115池+R_progress審議平台+各區計畫圖。看門狗腳本 ~/.hermes/scripts/ur_fresh_watch.sh。