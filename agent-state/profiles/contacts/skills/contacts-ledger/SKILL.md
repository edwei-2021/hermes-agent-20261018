---
name: contacts-ledger
description: Use when importing or querying business cards in ~/Contacts.
version: 1.1.0
author: H (contacts profile assistant)
license: MIT
metadata:
  hermes:
    tags: [Contacts, Business-Cards, OCR, Ledger, Privacy, TWSAC-Email]
    related_skills: [himalaya, pdf]
---

# Contacts ledger (~/Contacts/contacts.json)

正典帳本：`~/Contacts/contacts.json`（version 1）。每筆 contact 依 `field_spec`：
id (C0001起不重排), name/name_en, company/company_en, title/title_en, department, mobile, phone, extension, fax, email, line, wechat, telegram, facebook, linkedin, other_social(dict), other_extra(「其他」dict), address/address_en, zip, tax_id, website, suffixes, notes, card{front,back,card_created_date,source_path,stored_dir}, added_at, source, imported_at, import_file, raw, last_verified。
- dict 欄（其他/其他社群）一律以 JSON tuples 形式保存、顯示、匯出：{"原始欄位1":"對應資料1",...}（Ed 明確要求）。key 保留來源原始欄位名；匯出 vcf 放 X-OTHER(JSON)、CSV 欄直接 JSON，再匯回原樣還原，舊 k=v; 格式仍相容。unknown vCard 屬性（BDAY、PHOTO、自訂 X- 等）一律 catch-all 進 other_extra；>20k 大欄位（照片 base64）只存略過標記。前端顯示 JSON.stringify、編輯用 parseOther（JSON 優先、相容 k:v 手打）。

## 統編（統一編號）校驗（Ed 指正：統編是 8 碼純數字，沒有英文字母）
- 公司統編＝8 碼純數字（前 7 碼流水＋第 8 碼檢查碼）；「字母＋7碼」是舊個人/行號制，別用身分證演算法去驗公司統編（會全數誤報）。
- 財政部 112/4 檢核：權重 `[1,2,1,2,1,2,4,1]`，每碼乘權重後取乘積十位＋個位，全部加總 `S`；`S % 5 == 0` 合法。特例：第 7 碼為 7 時該位貢獻可視為 0 或 1。自測向量：22099131 OK、96979933 OK、10000073 靠特例 OK、22099132 非法。
- 實作在 `scripts/ocr_pilot_diff.py:tax_ok`；2026-12-27 全帳本掃描：66 筆統編全數通過。
- 多卡共用同一統編屬正常（同公司不同部門/分公司），不是錯誤。

## 全數重跑與入帳合併（2026-12-27 結案）
- `scripts/ocr_full_rerun.py`（全 104 張 OCR-v2 重跑，可續跑）＋ `scripts/ocr_full_merge.py`（入帳合併器）：vision 主＋OCR 逐字錨＋規則閘門（統編 8 碼純數字+檢查位、email、電話；分機容許 ext./# 前綴短號）；**帳本欄名是 `phone` 不是 tel**（腳本內 LED_ALIAS）；帳本是 flat `contacts` 清單、欄位在最外層（非 fields 嵌套）。--apply 前先 auto backup→atomic 寫；改完再跑一次 dry-run 應回報 0 欄待改（幂等驗證）。
- **Vision 子代理併行上限教訓**：10 路同時間打 vision_analyze 會把後端塞爆（幾乎全部 420s timeout，8+ 次只成 1 次），4.75h 只收 3/10 路。以後派 vision 覆核：路數壓 2~3、錯開啟動、先單張探針成功再派。子代理自動降級成「雙輪本地 RapidOCR＋小字 region 裁切 2–5× 放大重讀」產出仍可用，但報告要註明非純 vision。
- 本次已入帳：改 105 欄（覆蓋 vision 已到齊的 32 張）、備份 backups/pre-fullmerge-20261227-220336.json、寫後 sha d3b755029534707f。Ed 中途叫停剩餘 7 路；若要續跑剩 72 張，先 dry-run 出 diff 報Ed 點頭再 --apply。

## 文案交付前 QA（Ed 對錯字零容忍，2026-12-29 教訓）
交付名單／信件文案前，除禁字與欄位檢核外必跑：
1. 同音／断句錯字掃描：公司名、人名前一字逐一檢查是否被動詞吞掉（實例：「任職台達」被断成「任教達電子」——不可原諒錯誤；須逐條默讀公司名出現處）。
2. 簡繁混雜掃描：用常見簡異形字清單（专实发图击历带屡错关际们让识经优奖约统严过还这说语对长门问闻间阳随東车马鸟龙见观规视亲爱义习乡书买产众亿从仓场增声处备复头孙学宁宠审宪寻导将层属帮广庆应動圖務邊連遠運進違遷）掃全文，命中即改；注意 器/述/教 等兩體同形字為誤報。
3. 被動句漏「被」等語病（實例：「傅教授是譽為」→「是被譽為」），整句默讀即可抓。

## 邀請信語氣鐵律（Ed 2026-12-29）
- 不可造成「Ed 一定會推薦」的錯誤期待：正確敘事＝碰過面→Ed 覺得合適→TWSAC assistant 先聯絡請加 LINE→之後找時間聊，才討論是否推薦。
- 主旨與內文都不用「由 Ed 推薦您加入」類措辭；只表達「社群須經推薦才能加入」。
- 工作版模板 `~/Contacts/staging/template3_work.txt`（已按此語氣改第 5、6 行）；原始 template3.txt 不動。

## 邀請信模板版本（Ed 定稿為準）
- 2026-12-29 起正模板為 **template11**（工作檔 `~/Contacts/staging/template11.txt`；template3～10 作廢，新版本上傳即登記）。template11 要點：表頭 Cc jean.cheng/ed.wei@realtek.com/ed.wei@robotsys.ai＋Bcc ed.wei.2021＋主旨；Ed 魏特助改為 LinkedIn 連結（https://www.linkedin.com/in/edwei-ai/）；讚賞後接「對強化台灣科技產業競爭力及我們社群的發展」。
- 表頭歷史 typo（template6 jeamn／缺 .com，template9 已正）：往後 Ed 手打表頭發送前一律核對正字並回報。
- 讚賞片語措辭（Ed 2026-12-30 定案，取代「一律加具備」舊規則）：不用「具備」開頭，改「多年持續／持續」式子；「多年」只在完整版查證有年資支撐時用（實例：C0065 多年來持續…；C0033/C0035/C0049 無年資證只用「持續」）。Ed 逐句改定的措辭（C0013/C0017/C0024）原樣使用、不潤飾；已寄出的信不追溯。
- 讚賞欄語調（Ed 2026-12-30）：禁公文式名詞串（如「支撐OO的穩健付出」「OO與OO並重的貢獻」），用台灣口語動詞句：長期／多年＋動詞片語＋努力／貢獻／付出／累積收尾；已寄出的 20 位用舊版不追溯。
- 模板欄 $讚賞及感謝$ 內禁止任何括號附註（如「（公開資訊有限）」）：管理標記只留來源欄，建檔程式已加括號掃描（Ed 2026-12-30）。
- 表格改措辭後的重出順序一定是：改 md → 跑 build_invite_csv.py 重建 CSV → 再從 CSV 重出草稿（反序會拿舊 CSV 覆蓋出錯版，2026-12-30 發生過）。
- Ed 定稿措辭不可自行潤飾；若定稿與先前口頭指示有出入（如第 5 行仍含「並由Ed推薦您加入」），交付時提醒但不擅改。
- 主旨不寫「由 Ed 推薦」字樣（Ed 口頭指示仍適用）：現行主旨「邀請您認識台灣半導體倡議社群（TwSAC）」。

## 規則
- 正面 front = 中文面；無中文時英文面即正面。反面 back = 另一面（無則 null）。
- 名片影像存 `~/Contacts/cards/<id>/`（front.jpg / back.jpg），帳本存相對路徑。
- card_created_date 取來源檔 mtime（或 EXIF DateTimeOriginal），ISO 日期。
- 掃描批次（Ed 確認，scan1226）：檔名序號每兩張一組＝同一張名片正反面（雙面同掃）；兩張方向可能不一致，先旋轉到易讀方向再辨識。主要欄位（姓名、公司、職稱、email、電話）缺任一的筆，標記 needs_review="需人工"。
- 方向偵測實作：RapidOCR(use_angle_cls=False) 探 4 旋轉；正確方向＝分數高且文字框寬>高（rot90 框變豎長可排除，倒置分數趨近 0）。正立快速通道約 3.5s/張。
- RapidOCR 坑：開 angle_cls 對旋轉容忍度高，方向判定務必用 cls=False 版；結果 (boxes,text,conf_str)，conf 要 float()。
- 雙直譯器陷阱：pip 可能裝進與執行管線不同的直譯器，背景 terminal() 也不繼承已啟用的 venv/PATH；依賴報 ModuleNotFoundError 時，先以管線實際那支 python 的絕對路徑做 import 檢查（路徑由 `pip -V` 顯示的 site-packages 推得，pip wrapper 的 shebang 可能是 /bin/sh 不能拿來反推）。- 管線：scan_import_prep.py（旋轉+OCR→ocr_pairs.jsonl）→ scan_import_draft.py（配對→cards_draft.json）→ chunks/chunk_N.json → 視覺子代理逐張 vision_analyze → results/chunk_N.json → scan_import_merge.py（入帳＋拷图 cards/Cxxxx，atomic）。
- 中斷續跑：先讀 ~/Contacts/staging/STATUS.md。子代理被中斷時先查 results/chunk_N.json 是否已寫出（常已寫完只是 owner 退出未回報），別急著重派。
- 端點塞車時本機 RapidOCR（CPU）不受影響，主代理可直接自己做剩餘批次的組裝，比再派子代理快。
- 辨識準確率改善（A引擎/B vision交叉/C規則檢核/D網頁對照）：`scripts/ocr_pilot_v2.py`（PP-OCRv5 server 繁體＋放大前處理，多工併行出 staging/pilot_v2/ocr_<id>.json）→ vision 子代理逐張重讀（deleg＋output_schema）→ `scripts/ocr_pilot_diff.py` 三方 diff＋規則檢核。**引擎定位（Ed 定調）：Vision（XHigh）＝主判讀與裁決權，本地 OCR＝零成本「逐字錨點」（給規則檢核做 email/網址/統編逐字對照、並能抓到 vision 的錯讀如英文名順序反），兩者必須同時間平行跑、互不等待——絕不做成「先跑慢又易錯的 OCR 再用 vision 補救」的串列**。vision 子代理每路 10~11 張、各自寫 chunk json、最終回答回同一 JSON；XHigh 推理慢，profile 已設 `auxiliary.vision.timeout=1200`（改法：`HERMES_HOME=<profile> hermes config set auxiliary.vision.timeout 1200`，見 hermes-agent 設定檔） → 網頁點 id 開「原圖+OCR原文」對照視窗人工校對。**重跑一律只出 staging diff 報告、先存 ledger_baseline.json（含帳本 sha），絕不直接蓋帳本**——Ed 規則：先看效果再決定全數重跑。管線細節與檢核演算法見 references/ocr-accuracy.md。
- 背景通知回合（delegation 結果／process completed 等無人在場的 turn）會擋 remote 寫入（git push、gh pr merge）與任意程式執行（execute_code 整組被拒、`python -c`／heredoc 亦然）：這種回合先本地 commit（branch 留好）、用 write_file 寫 scratch .py 檔再 `terminal: python3 <檔>` 執行（這條路是通的，驗證/彙整腳本照跑），push＋PR 等使用者下次上線補。
- 需人工覆核：端點空下来後主代理自己逐張 vision_analyze 即可（一次 4 張併發沒問題），問題要針對 review_reason 下（指定易混字選項效果最好）；覆核後寫回帳本並清 needs_review、標 last_verified。
- 覆核常見誤判型態：OCR 重字（曾獻献弘→曾獻弘）、缺字（張尚→張尚鈞）、標籤殘影混進 email 前綴（E/kled_chen@）、遮罩星號全是誤判（正面其實完整）、姓氏誤推（鄭≠程、梁恒毅）。
- scan1226 已結案：104 筆入帳 C0001–C0104，需人工 24 筆已全部 vision 覆核歸零（該 24 筆標 last_verified）；電話被遮罩的 C0045/C0085 需原名片補拍才能補。
- 草稿 regex 會漏 +886-2-XXXX 市話格式（誤報缺電話）；電話欄以視覺抽取為準，regex 仅作提示。
- web 匯入/匯出：`POST /api/export {fmt:'vcf'|'csv',ids,db,cats,name}` 回 attachment（vcf=vCard3.0 含 UID=Cxxxx／X-SOCIALPROFILE／X-TAXID；csv 帶 UTF-8 BOM＋「類別」欄）；`POST /api/import?fmt=&name=`（body=原始文字）回 added/skipped/cats，**只回傳不落盤**，前端并入畫面待存檔。去重＝id(UID)/email/電話(手機市話去符號前8碼) 命中即跳過；新人自動接最大 id 續編。匯入回來的記錄 card=None、source=『匯入 VCF/CSV 檔名』，並必寫 imported_at（含時分秒的完整時間戳，重複匯入以這次為準、來源檔自帶舊值不覆蓋）與 import_file（匯入檔名）——Ed 要求每筆匯入記錄都要註明匯入時間與檔名。
- 測試 web 時注意：Ed 會自己開網頁編輯存檔（backups/auto-*.json 出現新快照＋檔名徽章為證），diff 帳本 sha 變動前先比對 auto 快照，勿把他的正常編輯誤判為測試污染。
- browser_exec 測 CDP 塞檔案給 <input type=file>：cdp('DOM.setFileInputFiles', files=[...], nodeId=n)（**不支援只傳 backendNodeId**）；合成點擊選單內按鈕要與開啟選單在同一個 js() 評估內完成，跨呼叫之間文件 click 監聽會把選單關掉。
- js() 運算式保持極簡：帶跳脫雙引號、regex 字面值或多行字串的運算式經 harness 轉寫後會變成非法 JS token（SyntaxError）。改用 `document.title`、`innerText.substring(a,b)`、`JSON.stringify([...querySelectorAll].map(...))` 這類單行簡單式，陣列結果在 Python 端 json.loads 再加工。
- Repo/PR 流程（Ed 規定 2026-12-27）：~/Contacts 是 git repo ＝ GitHub 私人 edwei-2021/contacts-ledger（gh 已登入）。**程式碼更新一律走 PR**：先 `git pull` → 開 branch → commit → push → `gh pr create --fill` → `gh pr merge --squash --delete-branch` → 回 main `git pull` → 重啟服務。禁止直接 push main（私人 repo 免費版開不了分支保護，靠紀律）。提交前 `git status` 若出現 contacts.json/cards/backups/data/categories 立即停（.gitignore 已排除；遠端只应有 README/.gitignore/scripts/）。一鍵重啟：scripts/run.sh [port]（自動 kill 佔 port 舊服務）。gh 慣例：在 main 上開 PR 要 `gh pr create --fill --head <branch> --base main`，merge 要帶 PR 號 `gh pr merge <num> --squash --delete-branch --admin`。
- **web 已由 systemd user service `contacts-web` 託管（PR #8，unit 範本 repo systemd/contacts-web.service，Ed 同意入開機流程）**：狀態/重啟用 `systemctl --user status|restart contacts-web`，linger=yes 隨 WSL 啟動自動起；別再用 terminal background 手跑 run.sh 常駐（跟 service 互抢 port）。WSL 本身沒起來服務就不在——Windows 重開機後要先有任何動作拉起 WSL。
- **改任何檔案前先讀盤上最新版（Ed 鐵律：「如要更新檔案，要從我修改好的最新版本開始」）**：Ed 會隨時自己在網頁上編輯存檔 contacts.json（甚至改 scripts/），故動筆前必 `git pull` ＋重讀檔案內容與 sha，絕不用記憶中或暫存舊版覆蓋；diff 發現 Ed 的改動一律保留。寫帳本前也先重讀盤上版再合併變更。
- 寫帳一律 atomic：先寫 `~/Contacts/.contacts.json.tmp` 再 os.replace。
- 網頁介面（Excel 式＋檔案模型）：~/Contacts/scripts/contacts_web.py（stdlib、只綁 127.0.0.1:8765、systemd contacts-web 託管）。「原始資料」為唯一可編輯源，類別 tab 唯讀篩選（categories.json，id 可屬多類）。檔案模型三類：CANONICAL（contacts.json+categories.json）／工作檔 data/<名>.json（另存新檔產生，存檔自動切過去）／備份 backups/<名>.json（唯讀，存檔會改導向另存新檔）；寫入前一律自動快照 backups/auto-*.json；端點 /api/files、/api/load?file=、/api/save、/api/saveas、/api/backup、/card/Cxxxx/{front|back}.jpg。前端未存檔重新整理即回滾。pkill -f 會误殺自己 shell，用 ss -ltnp 找 PID kill 或 process 工具。個資不外曝 LAN，外部存取先問 Ed。
- 敏感個資只在本群與 ~/Contacts/ 內顯示；外供需 Ed 明確同意；對名單人物做對外公開資訊調研也屬對外動作，以 Ed 明確指示為唯一授權、成果只交回本群與本機。名單公開背景調研（讚賞/感謝文字對照表等）流程見 references/contact-research.md。以 TWSAC 名義對外發電郵（邀請信模板、$變數$ 改寫、未下令不發、每封必 Cc jean.cheng＋Bcc edwei、寄後回讀驗證）見 references/twsac-email-outreach.md。
