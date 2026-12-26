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

手機 4G/5G＝另一支出口 IP，分流 591 售掛列表（家用 IP 2026-12-22 被標、單 IP 安全線 250 頁/日）。Ed 提案＋核准的灰色地帶升級：合規紅線與不碰驗證碼牆為硬條件。

## 檔案地圖
- 手機端正典：`~/Task1222A/scripts/mobile/phone_591_sale.py`（純 stdlib，零相依）
- 一鍵安裝包：`~/Task1222A/dist/591relay-v<N>.zip`（install.sh＋run.sh＋腳本＋README；重打包用 zipfile 保 external_attr=0755，本機無 zip 指令）
- JSONL 切行紀律（實機教訓）：所有 jsonl 讀寫只用 `split("\n")` 切行，**禁用 `splitlines()`**——它把 U+0085/U+2028/U+2029 也當換行，而 591 標題（房仲自填）會夾這些隱形字元且 `ensure_ascii=False` 不跳脫→一筆記錄被鋸成兩行、整包解析失敗（Unterminated string）。手機端 seen 重載／deliver 打包、收件端解析都受這紀律管。
- 收件端內建「斷列自癒」：解析失敗的片段與下一片拼回重試（json.loads strict=False）並記 heals 數；列數對帳公式＝宣告 rows − heals == 實收（否則 1 列被鋸成 2 行會誤判漏件）。有自癒墊底＝手機端舊版髒檔也不掉資料，升級非急件。
- 池驗證路徑：`/mnt/d/h-data/datacore` 是**目錄**（registry.db＋pools/），每池一個 db、表＝`records`(key, payload JSON)，非池名表、無 pk 欄——別憑記憶猜表名欄名，先 PRAGMA table_info；區域分佈用 `json_extract(payload,'$.town')`。D 碟 db 用唯讀 URI 開會 disk I/O error／unable to open＝退回一般 connect＋busy_timeout 只發讀取 SQL（同 housedb 教訓）。
- 坑（收件 cron 靜默失效）：no_agent cron 空 stdout＝不投遞，失敗完全無感——掛新收件 cron 後首輪必實查：日誌路徑是**檔案**且寫得進去（曾被占成目錄→整天沒收件還以為正常）、腳本有 +x、日誌出現 NOOP/OK 行才算「收件在跑」，勿以「沒告警」反推鏈路健康。
- 坑（v1 實機教訓）：TOKEN_FILE 預設必須＝`~/.phone591/bot_token`（私人目錄），**不得**跟著 PHONE591_STATE 飄到 SD 卡解壓目錄（v1 不一致→冒煙 FileNotFoundError，v2 已修）；token 讀不到要 log 略過、禁 traceback
- 坑（v2 實機教訓）：手機端 URL 必須逐字對 core adapters（`/v1/web/sale/list`，v2 漏 `web/`→實測 404）；改檔前和 adapters.py 逐字 diff 是必經步驟。install.sh 的 cron 步驟要驗 `sv status crond` 為 run，不能 `|| true` 吞錯（v2 缺 termux-services 時靜默失敗）
- 坑（設計層）：**bot 看不見自己發的附件、bot 也看不見其他 bot 的訊息**（Telegram 硬規則）→「另一支 bot 傳檔給我」不成立；正解＝GitHub private repo 當雙向信箱（v7 已上線）：上行 push_drop.sh（gz＋status.json 心跳）→本機 cron t1222a-drop-pull（0aa4e8833b62 no_agent 每 30 分）收件入庫；下行控制 drop_cmd.sh mode=run|pause [target=NNN]，手機 run.sh 開工前先 pull 再讀 cmd
- git over HTTPS 細則：token 走 credential.helper 讀密鑰檔（禁入 URL/config）；fine-grained PAT 使用者名稱要用 `oauth2`（`x-access-token` 會 invalid credentials）；clone 空 repo 要 `-c init.defaultBranch=main` 否則 commit 落在 master 推不上去；本機密鑰 `~/.hermes/secrets/591_git_drop_token`、手機 `~/.phone591/git_token`（皆 600）
- 暫停中（Ed 12-25 令）：cmd mode=pause 已下、手機 02:30 見 pause 不動 591。**下一目標＝台南市，優先東區→北區（成大圈），報告層依地址 geocode 對成大校區距離排序（雙源定錨）；再台南全市→台北中山→全市**（Ed 12-25）。復機前：手機 v10（regionid/city 由 cmd 驅動）、台南京區過濾參數一律手機 IP 單頁實測驗證，禁凭記憶硬填；首日先 2 頁冒煙。細則 RESUME-20261225.md 末兩節。
- 契約原則：**遠端持久指令（cmd target）不得蓋顯式入參**，優先級＝顯式 env/參數 > repo cmd > 預設（v7 實測：cmd target=220 蓋掉手動冒煙 TARGET=2 被 Ed 抓包）；pause 同理只管制排程（scheduler 傳 "sched" 參數），手動跑＝操作者明示意志不受擋。v10 曾因重裝 `rm -rf` 把當日 220 頁日額歸零→H 誤報 14/250 超額派工（12-25 事故）；v11 起 state/帳本住 ~/.phone591/state（安裝目錄外）＋帳本為真相，重裝不再洗。
- 坑：手機 404 要分層定位——591 API 的 404（URL）≠「交件異常」的 404（bot token 壞，Telegram 對不存在的 token 回 404）；log 行首有「交件」二字＝TG 段問題
- 排程（v6 起）：不用 Termux cron/runit（該機實測修不好），改 scheduler.py 常駐＋~/.termux/boot 自啟；Termux 被殺重開一次 Termux 即續，或重跑 install.sh
- 發布閘：每版 zip 都要跑假資料冒煙＋解包後 grep 斷言（URL/TOKEN/README 版號），本機綠了才發
- 交件契約/紅線推導：`~/Task1222A/HANDOFF-SPEC.md`
- 本機收件：`~/Task1222A/scripts/receive_phone_drop.py`（用 egressd venv python 跑；測資用 env `PHONE_RELAY_DB` 覆寫 DB，禁打正庫）
- 池：`t03_591phone`（raw 全量、不加預篩＝11-07 池紀律；1127A 半徑口徑在報告層套）

## 紅線（內建手機端，勿放寬；改常數要回 SPEC 改推導）
250 頁/日上限、目標 220（冒煙可 `PHONE591_TARGET=2` 覆寫）、20s＋抖動/頁、403/401/409/429/結構異常→熔斷 6→12→24→48h 到頂停手等人工（重置＝Ed 權限）。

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
- 落地順序嚴禁搶跑：①Ed 裝 v10 ②cmd mode=probe city=tn（城市探測 regionid1..12）
  ③讀 repo 回的 probe-*.json 判讀 ④sectionprobe=1 判區 id ⑤mode=scan city+regionid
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
- 日額真相＝max(state, 帳本當日行數)：load_state 自動回填、達 250 擋頁以帳本計。
- 螢幕回報：report() 寫 $D/STATUS.txt（任務範圍＋今日用量＋近 10 事件），install.sh
  自動掛 bashrc 橫幅；啟動報任務範圍、換區報區域名稱（Ed 令）。
- run.sh 遷移邏輯：偵測舊 `$D/state/state.json`→同日 pages 取大、breaker_until 取
  晚、usage 按行去重併入後刪舊址；遷移失敗不阻擋（印警示繼續）。
- 測試：`python3 test_v11.py <591relay目錄>`（7 項離線，含 run.sh 遷移 bash 實跑、
  fake HOME＋cmd=pause 迴避真掃描）。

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
**實機端到端已通＋自動收件雙向上線**：v6 首批 62 筆經轉發入庫；v7（dist sha 5244af19…）push→pull→收件→入庫全鏈本機實測綠（selftest 0 列不污染）、cmd pause/run 雙向通。對帳內建 drop_pull.sh：pages_today>250 或熔斷 L>0 → ALERT 進群；status 心跳＝每日至少一筆 ts 更新。v8 已實裝、全量單輪實機通過（220 頁/5426 列入庫、熔斷 0，約 70 分鐘跑完）。v9（sha 2c9af99d3ac0a162）＝JSONL 切行修正版，收件端自癒已上線、手機沒升也不掉資料，方便時再裝；token 沿用免重貼。本機發現超額→通知 Ed 停手機任務（或直接 drop_cmd.sh mode=pause）。
