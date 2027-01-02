---
name: phone-591-relay
description: Use when 部署/除錯/重跑 591 手機中繼（Termux 第二出口）或改其紅線契約。
version: 1.0.0
author: H
license: MIT
metadata:
  hermes:
    tags: [591, termux, egress, task1222a, realestate]
    related_skills: [tw-property-listing-scan, housedb-pipeline, egress-rate-control]
---

## When to Use
部署、除錯、重跑 591 手機中繼（Task1222A）；改動其紅線/交件契約/欄位映射；或 Ed 回報實機試跑結果要接手收件端時。

# 591 手機中繼（Task1222A）

手機 4G/5G＝另一支出口 IP，分流 591 售掛列表（家用 IP 2026-12-22 被標；單 IP 250 頁/日 v27 起由紅線降為參考警示線）。Ed 提案＋核准的灰色地帶升級：合規紅線與不碰驗證碼牆為硬條件。

## 檔案地圖
- 手機端正典：`~/Task1222A/scripts/mobile/phone_591_sale.py`（純 stdlib，零相依）
- 一鍵安裝包：`~/Task1222A/dist/591relay-v<N>.zip`（install.sh＋run.sh＋腳本＋README；重打包一律 `python3 scripts/pack_dist.py vNN`——五閘內建含 py_compile，zip 保 external_attr=0755，本機無 zip 指令；交付段同步追加 dist/DELIVERY-LOG.txt）
- JSONL 切行紀律（實機教訓）：所有 jsonl 讀寫只用 `split("\n")` 切行，**禁用 `splitlines()`**——它把 U+0085/U+2028/U+2029 也當換行，而 591 標題（房仲自填）會夾這些隱形字元且 `ensure_ascii=False` 不跳脫→一筆記錄被鋸成兩行、整包解析失敗（Unterminated string）。手機端 seen 重載／deliver 打包、收件端解析都受這紀律管。
- 收件端內建「斷列自癒」：解析失敗的片段與下一片拼回重試（json.loads strict=False）並記 heals 數；列數對帳公式＝宣告 rows − heals == 實收（否則 1 列被鋸成 2 行會誤判漏件）。有自癒墊底＝手機端舊版髒檔也不掉資料，升級非急件。
- 池驗證路徑：`/mnt/d/h-data/datacore` 是**目錄**（registry.db＋pools/），每池一個 db、表＝`records`(key, payload JSON)，非池名表、無 pk 欄、`created_at`/`updated_at` 為 int epoch 秒（切日期先 fromtimestamp，否則切片靜默錯）——別憑記憶猜表名欄名，先 PRAGMA table_info；區域分佈用 `json_extract(payload,'$.town')`。D 碟 db 用唯讀 URI 開會 disk I/O error／unable to open＝退回一般 connect＋busy_timeout 只發讀取 SQL（同 housedb 教訓）。
- **591 詳情頁 URL 正典格式（12-31 三重實證定案）**：租屋＝`https://rent.591.com.tw/{pk}`（裸 pk，SERP 索引＋本地三發 200/120KB＋225 頁對照）；自造的 `detail/1-{pk}` 591 無此路由，恒回 404 樣板頁（固定 11879B、同樣板＝清單格式錯而非下架）。售＝`https://sale.591.com.tw/home/house/detail/2/{pk}.html`（原本就對）。core adapters 舊碼曾內建假格式→詳情全 404（PR #34 修）。判 404 性質：同碼同 byte 數全軍覆沒＝格式錯；零星 404＝真下架。
- 收件（01-01 起）：drop_pull.sh 每 30 分 pull 後**靜默**跑两支 detail 入庫（Task1231A/ingest_phone_detail.py 租＋Task0101A/ingest_sale_0101a.py 售，只認 sale.591 URL；pk 去重冪等、raw gz→D 碟＋fields 全欄直通），失敗才 ALERT——detail-*.jsonl.gz 不在 NAME_RE（591sale/591rent）內，滯留 drop/ 不入 inbox 是設計（git 即 raw 歸檔層），別再當洞補。
- 解析正典同源：售詳情解析在 ~/Task0101A/detail_parse.py（fetch 與手機收件共用）；**import fetch_details_0101a 會觸發整段抓取迴圈**（腳本無 __main 守門），任何共用解析必走 detail_parse。
- 坑（收件 cron 靜默失效）：no_agent cron 空 stdout＝不投遞，失敗完全無感——掛新收件 cron 後首輪必實查：日誌路徑是**檔案**且寫得進去（曾被占成目錄→整天沒收件還以為正常）、腳本有 +x、日誌出現 NOOP/OK 行才算「收件在跑」，勿以「沒告警」反推鏈路健康。
- 坑（v1 實機教訓）：TOKEN_FILE 預設必須＝`~/.phone591/bot_token`（私人目錄），**不得**跟著 PHONE591_STATE 飄到 SD 卡解壓目錄（v1 不一致→冒煙 FileNotFoundError，v2 已修）；token 讀不到要 log 略過、禁 traceback
- 坑（v2 實機教訓）：手機端 URL 必須逐字對 core adapters（`/v1/web/sale/list`，v2 漏 `web/`→實測 404）；改檔前和 adapters.py 逐字 diff 是必經步驟。install.sh 的 cron 步驟要驗 `sv status crond` 為 run，不能 `|| true` 吞錯（v2 缺 termux-services 時靜默失敗）
- 坑（設計層）：**bot 看不見自己發的附件、bot 也看不見其他 bot 的訊息**（Telegram 硬規則）→「另一支 bot 傳檔給我」不成立；正解＝GitHub private repo 當雙向信箱（v7 已上線）：上行 push_drop.sh（gz＋status.json 心跳）→本機 cron t1222a-drop-pull（0aa4e8833b62 no_agent 每 30 分）收件入庫；下行控制 drop_cmd.sh mode=run|pause [target=NNN]，手機 run.sh 開工前先取回最新 cmd 再讀（v17 起走 api.github.com 直取，git pull 已棄用——見「v15–v17」節）
- git over HTTPS 細則（v24 現行）：手機端憑證一律 `source git_common.sh` 後用 `GGIT`（http.extraHeader Basic，token 唯讀 `~/.phone591/git_token`，不入 URL/config/第二檔）；fine-grained PAT 使用者名稱要用 `oauth2`；clone 空 repo 要 `-c init.defaultBranch=main`；本機密鑰 `~/.hermes/secrets/591_git_drop_token`、手機 `~/.phone591/git_token`（皆 600）；push 權限驗證＝`push --dry-run origin HEAD:refs/dryrun`（遠端零寫入）
- （已作废，12-28 依 RESUME-20261222/1225 恢復運轉，手機軌現跑台南市）~~暫停中（Ed 12-25 令）：cmd mode=pause 已下、手機 02:30 見 pause 不動 591。**下一目標＝台南市，優先東區→北區（成大圈），報告層依地址 geocode 對成大校區距離排序（雙源定錨）；再台南全市→台北中山→全市**（Ed 12-25）。復機前：手機 v10（regionid/city 由 cmd 驅動）、台南京區過濾參數一律手機 IP 單頁實測驗證，禁凭記憶硬填；首日先 2 頁冒煙。細則 RESUME-20261225.md 末兩節。
- 契約原則：**遠端持久指令（cmd target）不得蓋顯式入參**，優先級＝顯式 env/參數 > repo cmd > 預設（v7 實測：cmd target=220 蓋掉手動冒煙 TARGET=2 被 Ed 抓包）；pause 同理只管制排程（scheduler 傳 "sched" 參數），手動跑＝操作者明示意志不受擋。v10 曾因重裝 `rm -rf` 把當日 220 頁日額歸零→H 誤報 14/250 超額派工（12-25 事故）；v11 起 state/帳本住 ~/.phone591/state（安裝目錄外）＋帳本為真相，重裝不再洗。
- 坑：手機 404 要分層定位——591 API 的 404（URL）≠「交件異常」的 404（bot token 壞，Telegram 對不存在的 token 回 404）；log 行首有「交件」二字＝TG 段問題
- 排程（v6 起）：不用 Termux cron/runit（該機實測修不好），改 scheduler.py 常駐＋~/.termux/boot 自啟；Termux 被殺重開一次 Termux 即續，或重跑 install.sh
- 發布閘（全數必過）：每版 zip 都要跑假資料冒煙＋解包後 grep 斷言（URL/TOKEN/README 版號）＋含憑證樣式字的 b"***" bytes 計數閘＋**以最終 zip 本身跑 setup.sh --mock 全鏈**（現成：`bash scripts/test_setup_mock.sh dist/591relay-vNN.zip`；離線測法見 v13 節）——打包結構與安裝器假設漂移時實機只見「內容不完整」誤判沒下載完：`unzip -l` 列檔名檢查只配精確路徑（zip 帶 `591relay/` 前綴就配不上裸檔名），setup.sh 現兼容裸檔名與前綴兩式（前綴解出多一層→內容自動上移一层），但改打包格式仍須兩式都過 mock 測
- 版號完整性：發版/診斷前解包 dist zip 與磁碟 `scripts/mobile/` 逐檔 sha256 比對——版號可能不同而內容相同（v25/v26 zip 曾位元組全同），判手機實際內容以檔 sha 為準、勿以版號推。打包 .py 前必 `python3 -m py_compile`：批量字串置換的錨點斷言只防錯位，防不了吞括號破行。
- 交件契約/紅線推導：`~/Task1222A/HANDOFF-SPEC.md`
- 本機收件：`~/Task1222A/scripts/receive_phone_drop.py`（用 egressd venv python 跑；測資用 env `PHONE_RELAY_DB` 覆寫 DB，禁打正庫）
- 池：`t03_591phone`（raw 全量、不加預篩＝11-07 池紀律；1127A 半徑口徑在報告層套）

## 紅線與額度（內建手機端；改常數要回 SPEC 改推導）
**額度模型（v27 起，Ed 定案）：無每日限額**——每輪上限吃 cmd `cap=NN`（預設 200；Ed 逐輪下、每輪可不同，額度權在 Ed、不硬擋），詳見「v27 已交付」節。冒煙＝cmd cap=2 或 `PHONE591_CAP=2 bash run.sh`。單 IP 250 頁/日＝**透明參考線**（開工警示建議飛航換 IP，不擋）。類人節奏 pace_sleep（v14：白天 08–20 點 35～50s/頁、夜間 20～25s，每滿 10 頁歇 1～2 分鐘）、403/401/409/429/結構異常→熔斷 6→12→24→48h 到頂停手等人工（重置＝Ed 權限）——節奏與熔斷不受額度換軌影響。

## 部署流程（Ed 手機）
1. Termux 裝 **F-Droid 版**（Play 版背景排程已被閹、官方停更）。
2. zip 存 Telegram→Download；`termux-setup-storage`（**會彈 SAF 視窗，必須人工點允許**，視窗沒完成→~/storage 不存在）→`cd ~/storage/shared/Download`→`unzip -o 591relay.zip`→`cd 591relay`→`bash install.sh`。手機貼上常吃掉換行→指令一律用 `;` 串成單行交付。
3. install.sh：環境檢查（$PREFIX 含 com.termux）→pkg 裝 python/cronie/termux-services→sv-enable crond＋每日 02:30 排程（行尾標 `# 591relay-run`，冪等）→喚鎖→問 token（read -s）。
4. token：BotFather `/token` @h4ed_bot → 存手機 `~/.phone591/bot_token`（chmod 600，Termux 私人目錄，勿入 SD 卡/聊天/同步；外流即 revoke）。
5. 冒煙：關 WiFi、開**行動數據**，`PHONE591_TARGET=2 bash run.sh` → 群 -1004465846558 見 `591sale-*.jsonl.gz` 即成功。
6. 成功後本機掛收件 cron（附件落地路徑以第一筆真檔為準）。

## v10：換城市＝repo 指令（Ed 12-25 令台南）
- cmd 契約（正典 ~/Task1222A/CMD-CONTRACT.md）：mode=run|pause|probe、city=、
  regionid=、cityname=、sections=id:名,、firstd=id,id、sectionprobe=1、reset=1。
- 落地順序嚴禁搶跑：①Ed 裝新版 ②cmd mode=probe city=tn（城市探測，可加 ridstart／ridend 縮小範圍）
  ③讀 repo 回的 probe-*.json 判讀 ④區 id 以 htmlprobe 回的網頁原檔解析（原 sectionprobe=1 逐頁法已作廢——實測同一 rid 換頁參數回全同回應，挖不出區清單）⑤mode=scan city+regionid
  +sections+firstd。**未回填城市＝手機不動手**（禁硬編 regionid）。
- v9 讀不懂 probe/city 會解成 run 續掃台北 → 換城市指令必須等 v10 裝好才下。
- 假區警報：優先區本輪新增列區名不符率>80% 停手待覆核（只算本輪 start_byte
  後區段，用全檔尾會被上一區殘留誤報）。
- 測試教訓：PHONE591_CITY 於 import 期讀入，測試事後改 os.environ 無效，曾漏發
  真請求 → 離線測試必 monkeypatch http_get 硬擋網路。

## v11：用量帳本＝repo 正典＋螢幕回報（Ed 12-25 令）
- 逐頁帳本 `~/.phone591/state/usage.jsonl`（每頁一行 ts＋date＋mode）隨 push_drop
  上行到 drop repo `usage/usage-<device>.jsonl`（留尾 4000 行）——查當日用量先看
  repo 帳本，勿信 status.pages_today 單一來源；status 已附 pages_ledger 交叉欄。
- 當日累計真相＝max(state, 帳本當日行數)：load_state 自動回填；v27 起只供「今日累計」顯示參考，**不再擋頁**（日額擋頁已廢）。
- 螢幕回報：report() 寫 $D/STATUS.txt（任務範圍＋今日用量＋近 10 事件），install.sh
  自動掛 bashrc 橫幅；啟動報任務範圍、換區報區域名稱（Ed 令）。
- run.sh 遷移邏輯：偵測舊 `$D/state/state.json`→同日 pages 取大、breaker_until 取
  晚、usage 按行去重併入後刪舊址；遷移失敗不阻擋（印警示繼續）。
- 測試：`python3 test_v11.py <591relay目錄>`（7 項離線，含 run.sh 遷移 bash 實跑、
  fake HOME＋cmd=pause 迴避真掃描）。

## v20 鐵律（12-26 Ed 兩度糾正後固化）
1. **自家攔必寫白**：凡自家防線（熔斷/日額/閘門）擋下動作，螢幕與日誌必須寫「⛔自己人擋的，非591回應＋591零接觸」；591 真的擋才寫「【591擋的】HTTP 403」。Ed 明令：不讓他猜或誤解。
2. **探測也是請求**：probe/htmlprobe 同受熔斷管制（v20 起探測入口先查熔斷）。
3. **熔斷記出口 IP**（breaker_trip_ip）：到期後若出口 IP 仍＝被擋當時那顆 → 自動續留冷卻不重試；放行＝換網自動、或 cmd `reset_breaker=1`（Ed 明示）。
4. **drop_cmd.sh 是合併語意**（v2）：既有鍵保留、新鍵覆寫、`del=K1,K2` 刪鍵。教訓：整檔覆寫曾把 city=tn 蓋掉，手機退回預設台北 rid=1，Ed 看到的畫面完全無法解讀。下指令後必 `git show FETCH_HEAD:cmd/cmd.txt` 讀回驗證合併結果才算送達，勿以 push 返回碼報完成。
5. **驗尸包（v19/v20）**：run.sh 整輪輸出 tee 到 out/last_run.txt，隨 push 上行 status 的 `last_run_tail`；`cmd_src` 記指令送達路徑（https/git/stale）。H 診斷一律先讀 repo status，不要再請 Ed 截圖。

## v23：指令通道改純 git＋憑證統一（12-29）
- 根因兩條：①python 直取 contents 被 GitHub 404（見上節划掉處，雙機定案）②run.sh fetch 側 inline credential helper 用 `\"$0\" \"$1\"` 引號 bug→helper 收到垃圾參數→`could not read Username`（push 側 v17 前同款寫法但當時湊巧活了，別据此推「手機 git 不能帶憑證」——我犯過這個自相矛盾）。
- 正解（v23 主張，**當日被 v24 證偽**——store 檔由被遮罩層改寫的 printf 範本生成，永远是壞憑證）：~~cmd 收件＝`git -c credential.helper="store --file=$HOME/.phone591/cred" …`~~
- **驗收教訓：驗收必須用與上機相同的客戶端**（curl 驗過≠python 能跑）；install.sh 新增「收件通道 OK／上行通道 OK」雙驗（fetch＋ls-remote），git 端點與 api 端點的收離效果可能不同，不可互推。
- 本機端點詭案（雙機實测定案）：python urllib/http.client 對 api.github.com 恒回 404/401（同機同時 curl、git 全 200）——不是 token 問題，是 python HTTP 客戶端對 GitHub 端點这条路整條死；設備↔GitHub 傳輸一律走 git（curl 次之），驗收必用與上機相同客戶端。
- git 本體連不上 ≠ 401：手抓「repository not found/未授权」都要分得清；本地驗證 git 帯憑證用高 port 監聽時 store 檔 host 要含 port 才能匹配（非預設 port 的教訓，github.com 預設 port 不受影響）。

## v24：git 憑證改 extraHeader＋病根＝遮罩層改寫交付檔（12-29 夜定案）
- **真病根**：write_file/patch 交付的腳本裡，credential URL 範本 `https://oauth2:%s@github.com` 被 Hermes 遮罩層在**磁碟檔**上改寫成 `oauth2:***@github.com`（不只在工具輸出顯示層！execute_code python 讀 bytes 證實）。於是 install/run/push 寫出的 cred 檔永遠是假憑證 → store 法恒 128「Invalid username or token」，而手動以真 token 內嵌 URL 恒通。**教訓：凡交付腳本含 credential 樣式字串，打包前必用 python 讀 bytes 做 b"***" 計數閘**（遮罩層也命中 `XXX_TOKEN=值` 樣式，見記憶）；`oauth2:%s`（不含 @host）不被命中，短樣式安全。
- **v23 連環誤判記錄**（鑑識教訓）：①URLTEST 0 vs STORE 128 同時出現時，第一假設应是「兩條路徑用的憑證不同」（＝我寫的 cred 檔壞），而不是「手機 git 解析 bug」或「token 半死」；②我給 Ed 的指令裡 awk 印範本那行同樣被遮罩成 `***`，等於亲手寫了壞 cred 再拿它測 store——**給人的診斷指令也要過遮罩閘**。
- **v24 架構**：新增 `git_common.sh`（唯一憑證來源：GGIT 以 `-c http.https://github.com/.extraHeader="Authorization: Basic …"` 傳遞，base64 現算、不落檔）＋ `check.sh`（唯讀體檢：token 長度 93 閘＋GGIT ls-remote 判語）；install/run/push 全部改 GGIT，`~/.phone591/cred` 檔作廢。install 驗證失敗會自動跑 check.sh 再 die。
- 沙箱全鏈驗收（真 repo）：clone/fetch/show cmd/push --dry-run 全綠才發版（v24 sha12 1f902b9615c0）。
- **驗收鐵則升級**：token 死活的判準以「上機同傳輸路徑」（git 端點）為準，REST API 401 與 git 端點結果可分歧（fine-grained scope），勿以 API 單源判 token 死亡——本輪 Ed 的新 token 一開始就是活的。

## v25–v26：上行 non-fast-forward 卡死＋交付紀律（12-30 實機定案）
- **根因**：本機端會往 drop repo push cmd/歸檔 commit；舊 push_drop 不拉直接推→手機永遠 non-fast-forward，而 v24 的 rebase 在髒工作區靜默失敗（|| true 吞錯）→上行整條死。v25 正解順序＝打包→commit（`-c user.name…` 帶身分，rebase 重放需要）→`GGIT pull --rebase`→失敗才 stash 重試（再失敗保留本地提交不強推）→push 後**驗收 HEAD==origin/main**（"Everything up-to-date" 不算送達）。
- **終端逐字＝最強診斷**：「push 失敗（下輪自動重試）」是舊版文案、新版見「⚠ rebase 失敗，暫存髒檔重試／上行完成／⛔ push 未送達」——判手機版本以螢幕逐字對腳本文案，勿憑時間猜。
- **v26**＝install.sh 收尾自動補跑 push_drop.sh（裝完即補送前輪未推交件，Ed 動作壓到「存 zip＋貼一條 setup.sh」）。
- **sha 表雞生蛋**：setup.sh 在 zip 內，自身 sha 無法入表→新版的 warn「不在正典表」屬預期（5 秒後自動續）；發版後仍要 patch setup.sh SHAS 表，手機下次裝才認得。
- **交付教訓**：同一 vNN 名稱交付過不同內容的中間版→手機 warn＋Ed 存到舊檔混装。zip 檔名內容版號必須唯一；新 zip 發出時叮嚀「存這一份、舊的同名檔作廢」。
- **本機事實（勿再誤判）**：591relay 源碼**沒有**獨立 git repo——源碼正典＝磁碟 `~/Task1222A/scripts/mobile/`＋dist zip；`~/Task1222A` 下唯一 repo 是 drop-repo（交件信箱）。對 ~/Task1222A 跑 git commit/tag 不會成功（早前「PUSHED_OK」屬在別目錄的錯覺，查過：全盤僅 drop-repo 與 ~/.phone591/drop 兩個 591repo）。
- **補送驗收（12-30 實例）**：手機裝 v25＋手動 push_drop「上行完成」後，本機立即 `bash scripts/drop_pull.sh`→三包全收（12-29×2＋12-30 晨）16,275 列零不良入庫。

## v27 已交付（12-30，zip sha 18af2faea3dc，實機生效）：額度 repo 驅動、每輪制
- **模型（Ed 定案）：廢除「每日限額」，改每輪（每次執行）上限**：cmd 鍵 `cap=NN`＝該輪最多掃 NN 頁，預設 200（無 cap 鍵時）；Ed 逐輪下 cmd、每輪可不同（鍵持久，未改則下輪沿用最後值）。額度權完全在 Ed，不硬擋。
- 配套（已上碟）：target 鍵降為 cap 的向後相容別名（cap 優先）；隔日重置不再擋頁；帳本照記逐頁，螢幕/STATUS 報「今日累計 N 頁（無日額）·每輪上限 M 頁」；熔斷/換IP/節奏不動。reset_usage 機制不存在（無日額＝無歸零需求）。
- 實作機制（改碼前先認这三个點）：state 鍵 `run_start_pages`（scan 入口記開工時累計），本輪計數＝pages − run_start_pages；到數 `_fetch_page` 丟「⛔自己人擋的・本輪額度已到數」；超線警示在 scan 入口（今日累計＋RUN_CAP＞250 才報）。本機 drop_pull 的 >250 ALERT 已降為參考行（免常態誤報），熔斷 ALERT 保留。
- 單元測項 `scripts/test_v27_cap.py`（9 項全離線）：cap 優先序、壞值回退 200、到數必擋、昨日累計不擋本輪。案例算 run_start 差值要精確（off-by-one 會測出假 PASS/FAIL）。
- 實機生效判據：螢幕「今日累計 N 頁（無日額）·本輪上限 M 頁」＝v27 獨有文案；優先序 cap＞target（別名）＞200，持久 cmd 留 target 仍驅動本輪上限。
- 坑：下 cmd 前先對 CMD-CONTRACT.md／run.sh grep 清單核對鍵名——契約外的鍵手機端靜默忽略（白下）；持久性鍵（reset_breaker 等）用畢立即 `del=` 清除，否則未來熔斷被自動解除。
- 每輪制下「今日累計」照記、不歸零、不擋頁——帳本＝真相，任何洗帳路徑都視為事故重演；心跳只在收輪 push 時更新，輪中凍結＋熔斷 0＝正常非故障。
- Ed 定時要結案報告時：排單發 cron（自含 prompt：drop_pull 收件→status 心跳→池查數→投對應群），未結案報進度＋自行續排 +30 分，熔斷則報被擋細節待處置。

## 坑
- **必用行動數據**：連家用 WiFi＝同一出口 IP，兩邊加總爆 250 紅線。
- /sdcard 掛載 noexec：一切用 `bash x.sh`／`python3 x.py` 呼叫，`./` 會被擋；chmod 在 sdcard 無效。
- 交件走 TG bot sendDocument（bot 已是群管理員）；單檔上限 20MB，220 頁 gz 約 1–3MB。
- 403/熔斷歸因前先確認手機當下走哪張網：WiFi＝家中 IP（12-22 起已被標，必 403），
  5G/4G＝手機自己的池。手機 state 的熔斷不分出口，WiFi 踩雷會連帶著擋住乾淨的行動
  網路出口（12-25 夜實例：冒煙跑 WiFi→誤判「手機 IP 也被標」被 Ed 糾正）。冒煙/測試
  前必關 WiFi；回報熔斷時一併附推定出口。
- 熔斷計數在手機 `state.json`（跑在哪解壓目錄就在哪）；熔斷中整輪不出手不交件，隔日自然重試。
- 交件失敗留 out/ 目錄，`python phone_591_sale.py deliver` 補交。
- 改欄位＝手機端 conv_row 與 core `adapters.rows_sale_591` 兩邊同 PR（逐字一致，t03-591-row-v1）。

## 驗證狀態（12-25 v7）
**實機端到端已通＋自動收件雙向上線**：v6 首批 62 筆經轉發入庫；v7（dist sha 5244af19…）push→pull→收件→入庫全鏈本機實測綠（selftest 0 列不污染）、cmd pause/run 雙向通。對帳內建 drop_pull.sh：熔斷 L>0 → ALERT 進群；今日累計>250 自 v27 起為參考行非 ALERT；status 心跳＝每日至少一筆 ts 更新。v8 已實裝、全量單輪實機通過（220 頁/5426 列入庫、熔斷 0，約 70 分鐘跑完）。v9（sha 2c9af99d3ac0a162）＝JSONL 切行修正版，收件端自癒已上線、手機沒升也不掉資料，方便時再裝；token 沿用免重貼。本機發現超額→通知 Ed 停手機任務（或直接 drop_cmd.sh mode=pause）。

## v13：rid 範圍探測＋htmlprobe＋通用安裝器
- cmd 契約新增：`ridstart=NN ridend=NN`（城市探測 rid 範圍，預設 1..12）、`htmlurl=https://…` 配 `mode=htmlprobe`（抓一次網頁原檔，gz＋meta json 上行 out／，只記 1 頁、熔斷與日額同規）；run.sh 需把每個新 cmd 鍵 grep→export 成對應 PHONE591_ 環境變數並在 MODE 分支路由，三處缺一指令靜默失效。
- **探測參數空間陷阱**：探測用的 `regionid` 參數空間可能≠正軌掃描鏈的 city 參數空間（探測 rid 回別縣市的區、掛牌資料卻顯示該 rid 屬目標城市）。任何 rid↔城市↔區對應，採信前須與正軌 adapters 逐字 diff 參數名＋拿已入庫掛牌資料交叉驗證，兩源不符即停（座標向外驗證同規）；找區 id 的正道＝htmlprobe 抓列表頁原檔、從中解析 selectArea 對照表，不靠逐頁猜 id。
- **通用安裝器 setup.sh**（`~/Task1222A/scripts/mobile/setup.sh`）：自動找 TG 下載目錄最新 `591relay-v*.zip`；內建正典 sha 表 `SHAS="vNN:sha前12碼"`——發版順序固定＝最後重打包 zip→算 sha→才寫表（先寫表必漂移）；表外版號＝警告續跑、表內不符＝明講非交付原件；舊安裝目錄 `mv` 改名保留不 rm；帳本住 ~/.phone591 與安裝目錄無關。
- 安裝器離線測法：`--mock` 跳 Termux 檢查；HOME＝tempdir、PATH 塞樁檔（`pkg`→echo、用 python3 寫個 `unzip` 小腳本分裝 -l／解壓兩式、setup 呼叫時 zip 要給**絕對路徑**——setup.sh 會先 cd）、install.sh 在測資 zip 裡換成 stub，即可全鏈路驗到正典 sha 閘＋解壓＋收尾，免實機。

## v14：硬性截止（拖死型封鎖）＋探測跳格續跑
- **拖死型封鎖辨識**：591 邊緣節點可「連得上、每隔幾秒吐 1 byte、永不回完整回應」——urllib/socket 的 `timeout=` 會被每筆抵達的部分資料重置，**永遠不觸發**，整輪掛死（^C traceback 停在 ssl.read／_read_status）。這是 403 的姊妹手法；判別＝帳本無當日 403 記錄（status.breaker_until 仍是舊值）＋帳本心跳在某頁後中斷且 repo 無新 commit＝行程掛在該頁，不是被擋。
- **正解 `_get_hard`**：fetch 放 fork 子行程，父端 `Pipe(duplex=False)`＋`rd.poll(deadline)`，到點 `terminate()`——壁鐘截止不受慢速位元組影響。兩條死路都踩過：`multiprocessing.SimpleQueue.get()` **不支援 timeout 參數**（TypeError 被 except 吞掉→所有請求偽裝成 STALL）；`mp.Queue` 有 feeder 執行緒，子行程 put 後立即 terminate 會丟資料——Pipe 直寫才安全。子行程內異常要自己 send `("ERR", type)` 回傳（管道死掉只呈現 EOF，分不出原因）。
- **探測韌性**：探測迴圈單頁 NetStall＝該格記 `{"stalled": true}` 後續跑（舊版直接 raise 整輪作廢）；**連續 3 格拖死＝本輪退場**護 IP。htmlprobe 同走 _get_hard。
- **離線測拖死法**：本地 socket server 每 2 秒吐 1 byte 永不結束＝拖死源；斷言 STALL 總耗時有界（截止×次數＋重試等待）。測時注意 def-time 預設參數在 import 期綁定——事後改 `模組.常數` 改不到函式預設值，必以顯式引數注入（同 PHONE591_CITY import 期教訓的姊妹坑）。

## v15–v17：指令投遞韌性＋安裝劫持防護
- **舊指令幽靈病根**：run.sh 用 `git pull --rebase` 收 cmd，髒工作區（上行腳本隨時寫 status/usage）會令 pull 靜默失敗——手機拿著舊 cmd 續跑，現象＝「指令下了沒反應、手機一直做上一件事」。正解＝**HTTPS 直取**：`api.github.com/repos/edwei-2021/591relay-drop/contents/cmd/cmd.txt`，頭 `Authorization: Bearer <PAT>`＋`Accept: application/vnd.github.raw`＋UA，8 秒逾時，失敗印「⚠ 沿用舊指令」——**指令通道失敗必須吭聲，禁靜默**。git `fetch`＋`checkout FETCH_HEAD -- cmd`（髒檔不擋）只留作保險。
- ~~正解＝HTTPS 直取 api.github.com contents~~ **已被 v23 取代（12-29 雙機實測：python urllib/http.client 對本 repo contents 一律 404，四種標頭組合、本機手機皆然，而同機同時 curl/git 全 200——python 直取這條路整條是死的，之前用 curl 驗收、交 python 碼上機＝自騙）**。指令通道正解＝**純 git**（見 v23 節）。
- **互動式驗證兜底**：git 驗證失敗會回頭互動問 `Username for 'https://github.com'`——Ed 會以為 token 不見而重貼。所有手機端腳本頂部 `export GIT_TERMINAL_PROMPT=0`：驗證失敗直接報錯、下輪重試，git 永不開口要帳號密碼（token 住 ~/.phone591/git_token，安裝沿用舊檔是預設路徑，本來就不該再問）。
- **安裝劫持雙管道（都會造成「裝了新版卻跑舊版」）**：①install 採 `pgrep scheduler.py || 啟動` 會讓舊常駐存活——它的目錄已被安裝器 mv 走、記憶體仍綁舊碼路徑，週期到就起舊版 run.sh＋舊指令劫持執行。install 一律先 `pkill -f scheduler.py`＋`pkill -f phone_591_sale.py` 再起新常駐。②舊終端机的 cwd 黏住被 mv 目錄的 inode——提示字元顯示同一路徑，`bash run.sh` 相對路徑卻打到備份舊檔。對策＝setup.sh 收尾給**絕對路徑指令**＋run.sh 偵測自身 `$D` 含 `*.bak-*` 直接擋下示警。回報「跑了但行為是舊版」先往這兩條查。
- **長程工作每单元必印進度行**：探測/掃描迴圈每頁 report() 一行（✓ 總件數＋樣本區名，或「拖死跳過」），勿只最後一次寫檔——Ed 對空白終端會回報「卡住/沒訊息」，螢幕靜默即視為掛死。
- **實機診斷資料優先、截圖其次**：直接 pull drop repo 判讀——`drop/` 最新時間檔看 rids/stalled、`status/status.json`（pages_today 增量對帳是哪一輪、`breaker_until` 必換算成時鐘看**是否已過期**，勿拿舊板凳值誤報正被熔斷）、push commit 節奏＝執行節奏。vision 服務會整段掛（多次逾時），診斷不要卡在截圖上。
- **測 token／直取路徑時，勿把密鑰檔的 cp/rm 捆進同一指令**——觸發審批詢問、Ed 沒秒回就整段封鎖；驗端點用 curl `-o /dev/null -w %{http_code}` 唯讀探測即可，驗證過頭反而卡死交付。
