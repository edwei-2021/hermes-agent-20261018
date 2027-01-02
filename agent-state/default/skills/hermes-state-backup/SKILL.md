---
name: hermes-state-backup
description: Use when 備份/恢復 H 自身狀態（skills、cron、記憶、設定）到 GitHub repo。
version: 1.0.0
author: H
license: MIT
metadata:
  hermes:
    tags: [backup, restore, disaster-recovery, github]
    category: devops
---

# Hermes 狀態備份（家備份）

## When to Use

- 動到 skills/profiles/cron/systemd 後要鞏固到遠端；或被要求「備份/恢復 H」。
- 災後重建（機器壞了）。

本機 `~/.hermes` 是活體，`https://github.com/edwei-2021/hermes-agent-20261018`
的 `agent-state/` 分支目錄是離線備份（Ed 12-01 指示：新 skills/相關更新都進 repo，
機器壞了能照 `agent-state/RESTORE.md` 重建 H）。

## 日常同步（正典路徑，勿手動重發名）

- **正典腳本＝`~/.hermes/profiles/sysops/scripts/hermes_home_sync.sh`**（手動/驗證都跑這支）。
  `~/.hermes/scripts/hermes_home_sync.sh` 自 12-31 起為**正典的相同拷貝**（diff=0；改腳本只改正典再 cp 過去，勿讓兩支分岔）——
  12-22 實誤跑舊拷貝（profiles 硬編名單漏 sysops/reviewer）觸發 231 檔刪除守衛；
  12-31 又誤跑舊拷貝一次（舊版缺 ipynb/freqtrade/qlib 排除）→ qlib 源碼＋notebook 被推進 PR 分支，事後以正典重推收斂。手動跑前必 `diff` 兩支確認一致或直接用正典絕對路徑。
  正典版三個修復都在：profiles 用 glob、plugin tests 白名單、env-var grep 單 `=`。
  手動跑法一律 `bash sync.sh > $LOG 2>&1; echo EXIT=$?` 再驗遠端 tag。
- **PR 流程（Ed 12-01 指令：所有更新走 PR，不直推 main）**：sync 只推
  `agent-state-sync` 分支＋**每次留 `sync-YYYYmmddHHMMSS` tag**（force-push 蓋不掉回滾錨）
  並開/更新 PR；tree 與上次推送相同則跳過不重複推；合併由 Ed 決定。
  main 有 branch protection（enforce_admins）。
- **治理（2026-12-01 外部稽核後）**：H 現用 Ed 的 device-flow token＝admin scope，
  理論上能自併 PR／關保護／碰 Ed 全部 repo——**故 H 永不自行合併 PR、永不動 branch
  protection**；緊急直推 main 僅 Ed 本人操作（DELETE protection→push→PUT 回，見 ROLLBACK.md）。
  待辦：Ed 換發僅限本 repo、無 Administration 的 fine-grained PAT 給 H。
- 回滾語意坑：`git checkout <舊commit> -- agent-state/` 不會刪新增檔（overlay 語意），
  用 `git restore --source=… --staged --worktree`；回滾後先停 sync cron＋live 端
  `rsync --delete`，否則下次同步把回滾抵銷。每週提醒附未合併 PR 清單。
- 排程：cron `hermes-home-sync`（87c94ccd04a8，週一 03:30 no_agent），有 push 才報 TG Home。
- **歸屬（12-06 sysops 拆分後）**：home-sync、狀態快照、D 碟備份提醒、1206B 等系統層排程正典在 `~/.hermes/profiles/sysops`（cron jobs.json＋`scripts/`）；default 同名腳本已凍結勿改。衛星 cron 於 gateway 重啟後才受服務，交付以 prompt 內 `hermes send`（default 憑證）投 TG Home。
- 工作 clone：`~/hermes-agent-20261018`（scratch 會被清，勿放 scratch）。
- **工作區文件会被 sync 抹掉**：sync 收尾 `checkout main + reset --hard origin/main`，
  大量刪除守衛中止時也 `git checkout -- agent-state`——未 commit 的 RESTORE/ROLLBACK
  編輯都會回舊版。改完根目錄文件先確認 sync 已把它 commit 進分支再跑；跑完要看新版
  用 `git checkout origin/agent-state-sync -- agent-state/RESTORE.md agent-state/ROLLBACK.md`。
- 偵測既有 PR 用 `gh pr list --repo R --head <branch> --json number,url`（`gh pr view` 沒有 `--head`，會靜默走到 pr create 撞「already exists」）。
- **gh 指令一律帶 `-R edwei-2021/hermes-agent-20261018`**：12-09 實測 `gh pr merge 6` 在 sync clone 目錄內被解析到 **NousResearch/hermes-agent#6**（上游同号 PR，幸已 MERGED 成 noop）；合併後必用 `gh pr view N -R …` 驗 state=MERGED＋mergeCommit oid，再 fetch main 抽驗 head 關鍵行。
- **驗分支 head 必以遠端為準，本機 remote-tracking ref 可能是陳舊的**：sync clone 的 fetch refspec 曾只收 main（`+refs/heads/main:refs/remotes/origin/main`），`origin/agent-state-sync` 就停在數週前的舊 commit——拿它抽驗會大誤判「分支缺十萬行、目錄缺收」而白查一輪。驗法：以 `git ls-remote origin refs/heads/<branch>` 或 `gh pr view N -R … --json headRefOid` 為準；發現 ls-tree 結果詭異先比對 ls-remote sha，sha 不同＝tracking ref 舊，一次改對 refspec：`git config remote.origin.fetch '+refs/heads/*:refs/remotes/origin/*' && git fetch`。
- **合併前必驗 PR head 內容，不信本地記憶**：曾發生 sysops 拆分落地程序用內嵌模板重寫 run_*.sh，把先前 sed 的改道（TG Home 目標）蓋回舊值→快照带舊值進 PR；`git show <PRhead>:<path>` 抽验關鍵行才合併。同理本機改檔若遇上可能的遷移/部署重跑，隔日要再 grep 一次現行檔。若抽驗發現髒值：先修本機→重跑 sync 讓 PR 更新→再驗一次 head，髒 head 不可請 Ed 合併。
- **改道/交付目標要審四層，缺一層就漏**：(1) 腳本預設值（tgwrap.sh `target=` 行、run_*.sh）(2) cron prompt 內文 (3) job 的 `deliver` 欄 (4) job 的 `failure_deliver` 欄——failure_deliver 在建立 job 時無聲繼承來源對話的 chat id（含 DM），失敗通知會繞過所有腳本修正直達舊目標。查殘留用逐欄掃描：`json.dumps` 每個 job 欄位比對舊 chat id，`origin` 欄屬溯源 metadata 可免（deliver 已明示時）。改欄用 `HERMES_HOME=<profile> hermes cron edit <id> --deliver/--failure-deliver <目標>`；`cron add` 的排程是**位置參數**（`"every 10m"`），無 `--every` 旗標。批次迴圈用明確 `for`，別用 `xargs -n1 -I{}`（互斥、靜默不執行）。
- **路由標籤必須綁死 chat id**：「TG Home」之類標籤曾被執行者各自解讀（有人認知為 DM、有人為群）導致反覆「修正」回滾——腳本註解與守衛判定一律寫死完整 chat id＋「見 guard 腳本」指引，不用裸標籤。
- **防回滾守衛模式**（tg-home-guard，sysops cron no_agent 每10m `guard_tg_home.sh`）：腳本預設值可能被部署/其他執行者改回時，加一支守衛 cron——只比對「路由行」（`telegram:` 前綴引用，註解中的說明性數字不算命中）→自動 sed 回正典→把事件帶時間戳寫 `~/.hermes/data/tg_home_guard.log` 供與回寫者對時鐘揪兇。守衛存在≠揪到兇手，日誌是用來關聯 cron runs 時間的證據鏈。
- **PR 合併只发生在有人在場的對話**：v1.0.0 起无人值守輪次（cron/webhook 起跑）物理禁止 merge PR／push main；sync cron 只推分支＋開 PR 仍合規，合併動作留給 Ed 在聊天中核准。
- **sync 的 exit code 會被管線洗掉，推送與否只認遠端證據**：密鑰閘 exit 2／刪除閘 exit 3 都會先清理工作區再退出，若指令写成 `bash sync.sh | tail`，管線 exit code 永遠是 tail 的 0 →「看起來成功、其實沒推」。正確跑法：`bash sync.sh > $LOG 2>&1; echo EXIT=$?`，並用新 `sync-*` tag 或 `git ls-remote` branch sha 變化確認推送；「工作區乾淨＋tag 未新增」＝有閘中止，去 log 找中止原因。
- **上游外掛的測試檔自帶假密鑰（sk-…）會觸發 sync 密鑰閘**：新裝/升級帶進的外掛若含測試假鑰，gitleaks 主掃與 regex 備援兩層都會命中而靜默中止——白名單要**同時**加在 gitleaks 的 allow tuple 與 grep 備援的 `-vE`（只改一層另一層照擋），路徑用 `plugins/<name>/tests/` 層級。
- **備援 regex 的 `EAA…` 規則必須限定引號前綴**（`["']EAA…`）：ipynb/js 內 base64 blob（PNG 尾串 `…EAAExx…SUVORK`）會命中裸規則造成假陽性中止；改規則時正典＋拷貝兩支同改。
- **升級後備份鏈要跟隨版本**：`agent-state/patches/installed_commit.txt` 每次 sync 由 `git rev-parse HEAD` 重生成，但 PR 未合併前 repo 錨點仍指舊版——照 repo 恢復會回到升級前的 commit，故「合併升級後的 sync PR」是升級檢查清單的收尾項。
- 掃描器附大量刪除防呆：單次將刪 >200 檔即中止（來源目錄意外為空／掛載丟失時救你）；
  **守衛觸發時先分類再放行**：把刪除清單逐筆依路徑分類（新排除規則故意排的 venv／上游源碼／ipynb＝可放行 vs 真實內容檔＝漏收事故），整批皆屬故意排除才放行——用 sed 改門檻的一次性副本（`sed 's/-gt 200/-gt 99999/' 正典 > /tmp/xx.sh && bash /tmp/xx.sh`），**本檔門檻絕不調低**；放行後以正典重推收斂，並驗 `git diff --diff-filter=D origin/main origin/agent-state-sync` 淨刪除=0 才算收干净。刪除來源常見根因＝任務目錄 glob 漏收頂目錄或 profiles 硬編名單，先補收集再放行，別用放寬掩蓋漏收。
  全歷史重掃用 `gitleaks detect --log-opts="--all"`，結果只認路徑含 `agent-state/` 的
  命中（hermes-agent 上游測試假鑰會命中上千條，先過濾再判讀）。

- `env-var-names.txt` 每次 sync 由 hermes_home_sync.sh **重新產生**（repo 內手改會被下次 sync 蓋掉）：要修清單必須改正典產生器。12-09 實測根因 bug：主 .env 用 `grep -oP '(?=\s*==)'`（雙等號 lookahead）導致 TELEGRAM_BOT_TOKEN/LINE_CHANNEL_* 等主實例核心密鑰全部漏列——正則要與衛星迴圈同樣用單 `=` lookahead；修後驗法＝產生器輸出數對比 `cut -d= -f1 .env` 實數。

## 備份範圍（教訓）

- 收：skills（排 `.hub/`——內有 53M index-cache）、cron/jobs.json、memories、
  scripts、profiles 衛星（SOUL/config/skills/memories/cron/scripts/plugins/hooks/skins）、
  config（只含 env **名稱**引用，無密鑰值）、data 狀態檔（<1MB，排報告 md/池/日誌）、
  systemd units、本機補丁＋installed commit、`agent-state/tasks/`（各任務目錄的
  腳本/設定/報告，單檔≤500k，排 jsonl/db/pkl/zip/xlsx/log/圖/ipynb/上游clone與venv）。12-29 補齊收錄清單（目標=repo+h-data 足以重建 H 除密碼）：`~/Task* ~/共同任務* ~/CommonTasks ~/purchase ~/HousePurchase ~/tw-writing ~/Rebuild202612 ~/HouseDB ~/Contacts ~/LineGroups ~/ProjectReview ~/Track1122A ~/EgressGate ~/CryptoResearch`；不收 ~/models（權重）、~/hermes-backups（本地副本）、~/opamp-sky130（非 H 狀態）。**rsync 模式存進 bash 變數時禁加引號**——引號是字面字元、rsync 永遠不匹配（曾令 .bak∕.tmp∕venv 排除靜默無效，密鑰閘被上游假鑰打爆）。
- 禁：`.env`/secrets/auth.json（任何情況下不進 git；進 git 的每組 rsync 都帶機密
  檔名排除 .env/*.pem/*.key/*credential*/*token*.json/*cookie*/auth.json/.netrc）。
  掃描器=gitleaks 主掃＋regex 備援（含 sk-ant/sk-proj/GOCSPX- 等帶連字號格式；
  純 `sk-[A-Za-z0-9]{32,}` 會漏這些），命中即中止並清理工作區。`data/` 收集用
  副檔名白名單（json/yaml/txt/csv/md＜1MB），不用裸 size 篩（二進位 grep -I 看不到）。
- 坑：`find -size -1M` 按單位進位只命中 0 字元檔→用 `-size -1000000c`；
  `find -exec rm` 會被 hardline 拦截→用明確 glob `rm -f`；rsync `--exclude=**/_*`
  前必先 `--include=**/__*__*`，否則 `__init__.py` 一起被吃掉；set -euo pipefail 下
  任何 grep 無命中會靜默中止整支腳本→全部 `|| true`。
- cron jobs.json 含 last-run 時間戳，每次同步難免小 drift commit，正常。

## 災後重建

照 `agent-state/RESTORE.md`（順序不可亂）：WSL 前置（/etc/wsl.conf systemd＋linger）→
裝 gh＋`gh auth login`→ clone 備份repo 才拿得到文件→ hermes-agent 本體（upstream_url
＋installed_commit，commit 不在 upstream 時以 changed_files.txt 為準）→ git 層還原
（rsync --delete）→ **對話快照覆蓋先於啟動服務**（停 gateway、清 state.db-wal/-shm）→
Ed 重建 .env → systemd enable（不 --now，catchup timer 验证过后才start）→ 驗證清單
→ 確認前暂停 hermes-home-sync（否则半成品狀態被推上repo）→ 向 Ed 報到問現行任務狀態。

## 大資料層（D 碟，Ed 手動備份）

- 靜態池正典已集中 `/mnt/d/h-data/pools/`（geo_pool、rentpool），原路徑
  （~/.hermes/cache/geo_pool、~/.hermes/data/rentpool）為 symlink→正典路徑不變。
- 教訓：live SQLite（state.db）不可搬到 /mnt 9p 碟跑——鎖不可靠會 corruption；
  改 `h_state_snapshot.sh`（cron h-state-snapshot-daily 04:10）用 python sqlite3
  .backup（唯讀 uri＋timeout 60＋integrity_check）＋tar 主與所有衛星的
  sessions/memories/cron/data → /mnt/d/h-data/h-state-snapshots；GFS 輪替日 7/週 4/月 6；
  先 .part 再 gzip -t 驗證；成功靜默、失敗才輸出→TG（deliver telegram）。
  快照全在同一顆 D 碟：D 若與 C 同顆硬碟＝同陪葬，異地靠 Ed 手動備份。
  池含來源已下架的歷史物件，「可重建」只對現存資料成立——D 碟池備份別省。
- 任務資料池鏡像：`/mnt/d/h-data/task-data-mirror/`（h_state_snapshot.sh 每日增量
  rsync 各任務目錄的 jsonl/db/sqlite/pkl/xlsx——append 型歷史，來源下架後重抓救不回，
  git 層有意不收這些檔，此鏡像是唯一保護）。
- 调 Ed 備 D 碟：cron h-data-backup-reminder 週一 09:00→TG Home（含快照新鮮度 >26h ⚠️）。

## 新裝東西後

新 skill/profile/系統服務：確認在同步範圍内，然後跑一次同步腳本。
profiles 收錄清單在 hermes_home_sync.sh 曾是硬編名單（12-06 建 sysops 後 12-07
才發現漏收，已改 glob `~/.hermes/profiles/*/`）；教訓：新建 profile 後務必驗
`ls agent-state/profiles/` 有它，別信清單自動涵蓋。任務目錄由 glob `~/Task*` 收錄——
**任務目錄一律命名 `~/Task<名稱>`**；無 Task 前綴的工作區頂目錄會靜默漏備份，發現後 rename 成 Task 前綴（比改腳本清單快，注意同步後內容落在 `tasks/<名>/<名>/` 下層），
再用 `git ls-tree <PRhead>:agent-state/tasks` 驗證收錄（注意 rsync 來源無尾斜線
→內容落在 `tasks/<名>/<名>/` 下層，不是目錄不存在）。systemd unit 名字必須
hermes-* 才會被 `cp hermes-*` 收進去。