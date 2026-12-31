# TWSAC 對外電郵（邀請／招募信）

代 TWSAC 寄發邀請或招募電郵的流程與鐵律。寄件帳號一律 twsac.assistant@twsac.org（himalaya 帳號 `twsac`，v3.x 指令見 himalaya skill）。正模板與措辭規則見 SKILL.md「邀請信模板版本」段（Ed 會連續上傳 templateN 改版，新版上傳即登記、舊版作廢）。

## 授權閘門（Ed 鐵律，無例外）
- 未經 Ed 對該批次明確下令：**一封信都不發、任何來信都不回**（收到回覆時只在本群向 Ed 報告，不代回）。
- Ed 下令發／回信時，即使他没指定，每封一律 **Cc jean.cheng@twsac.org、Bcc ed.wei.2021@gmail.com**（正模板表頭已自帶 Cc/Bcc/Subject 三行，照抄後仍需核對信箱正字）。
- 任何情況下不自動群發、不排程發送；未經下令一封信都不發。「過 Ed 的眼」可以是逐封核可，也可以是他一句批次指令（「依草稿發 11–20 位」）覆蓋整批——批次指令即該批授權，照單全發即可，勿再逐封追問。
- Ed 對「表頭信箱疑錯字」的提問未回覆就直接下令發送時：以鐵律為準（Cc 必須實際送達 jean.cheng@twsac.org 等正確位址），修正顯見錯字（typo、缺 TLD）後發送，並在回報中逐字標明改動與「若不認同可還原」；不照抄必然退信的位址。

## 產草稿（名單→信件）
- 資料源：`~/Contacts/TWSAC_邀請表格_*.csv`（UTF-8 BOM，10 欄；第 7 欄尊稱、第 8 欄讚賞＝模板欄，均已過 Ed 定稿）。變數插槽在正模板：`$收信人尊稱$`、`$讚賞及感謝$`，套完 `assert '$' not in body`。
- 表頭三行（Cc/Bcc/Subject）從模板拆出直接進 .eml；`To:` 由 CSV 電郵欄產生，**多地址（「 / 」分隔）要改成逗號分隔**才是合法標頭。
- 草稿檔命名 `staging/draft_<id>_test.txt`（無 From）；發送檔 `staging/send_<id>.eml`＝草稿前補 `From: TWSAC Assistant <twsac.assistant@twsac.org>`。皆留 staging，不進 repo。
- 表格改措辭後重出順序：改 md → `python3 staging/build_invite_csv.py`（自帶全項檢核，含「模板欄括號附註」掃描）→ 再從 CSV 重出草稿。反序會拿舊 CSV 覆蓋出錯版。
- 整句默讀：「我們進一步了解您＋讚賞欄＋，對強化…」逐條唸過再交付。

## Ed 指示改寫措辭的對帳規則
- Ed 下修改指令常給「舊句 → 新句」引文，偶爾 id 打錯（如寫 C017 實指 C0013）。**以引文精確比對為準**：拿舊句在表上找唯一命中列，assert 該列 id，回報「引文對到誰」再改；找不到唯一命中就請示，不猜。
- 他改定的句子原樣寫入，不潤飾、不「順句」。

## 發送程序
1. 單批多封：先逐封組 `send_<id>.eml`，再一個 shell 迴圈依序 `himalaya message send -a twsac < send_<id>.eml`（任一封失敗即中斷回報，勿靜默跳過）；一批 ≥5 封時每封之間 `sleep 2` 節流，降低被 SMTP 端擋的風險。
2. 寄後逐封回讀驗證：`himalaya message read <id> -m sent` 核對 To／Cc／Subject；Bcc 不出現於 Sent 屬正常（寄件檔已含 Bcc 即算送達）。Sent id 連續遞增，批次起訖 id 記進回報。
3. **發送≠送達，每批寄出後必掃退信**：寄後（含之後數小時）查 INBOX 有無「Undelivered Mail Returned to Sender」（MAILER-DAEMON），`message read` 退信原件，以 `<地址>: host` 抓失敗收件人、`said: 5NN` 抓錯誤代碼（內文行會斷行，先併行再 regex）；退信不等於全部送達，回報 Ed 後由他決定重發與否，不擅重發。
4. **Spamhaus 黑名單陷阱**：寄件伺服器 IP 被 Spamhaus 列出時，Microsoft/O365 託管的收件域名全部 550 5.7.1 硬退（退信可能延遲數小時才到）；大規模發送前先查寄送 IP 的 Spamhaus 狀態，除名要由郵件主機管理者（Ed）處理。「550 5.1.1 User Unknown」則是地址本身不存在，要重查地址、與黑名單無關。診斷做法見 himalaya skill `references/deliverability.md`（DNSBL／SPF／DMARC 查詢、除名路徑）；rDNS 像 hinet-ip 池不代表動態 IP，先問 Ed 別自行斷言。
4a. **退信後重發前先同步地址**：Ed 改地址只改正典 `contacts.json`，邀請表 md 與 `staging/twsac_people.json` 快照會留舊值——重發前把三處一起同步到帳本正字（改 md、改快照、重建 CSV、重出草稿），再寄；build 腳本的 `email mismatch` 檢查就是漂移探針（它比對的是表格 vs 快照，快照過時也會誤報，以帳本為準），報出 id 即全鏈查一遍。
5. 「有回信提醒我」類需求＝掛 no_agent cron 看門狗（profile scripts/ 下放掃描腳本＋baseline 檔，空 stdout 即靜默、有新增才回報本群），現成例：job `twsac-inbox-watch`＋`inbox_monitor.py`＋baseline `~/Contacts/staging/reply_seen.txt`；監視只回報，未經下令不回信。
6. 向 Ed 回報：進度 X／50、每封 id＋收件人表、以及本批改動措辭標記。

## repo 卫生
- `~/Contacts/` 根下生成的敏感文件（TWSAC_*.md：讚賞對照表、社群說明等）已被 `.gitignore` 以 `TWSAC_*.md` 模式排除，`git add -A` 不會誤推；新增此類產物一律沿用該命名或直接進 staging/。
