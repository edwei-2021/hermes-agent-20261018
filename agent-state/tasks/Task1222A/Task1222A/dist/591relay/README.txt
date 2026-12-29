591 手機中繼 591relay v22 — 安裝三步

【本版新增 v22】① 403 歸因分流：第三方站（例樂屋）擋下≠591 擋，不再連坐拉斷
591 熔斷，螢幕標示寫實際站名。② 指令收件失敗改印一行白話＋HTTP 原因，不再吐
traceback。（v21：指令直取失敗只印一行、驗尸包 last_run 上行）

【本版新增 v11】① 用量帳本：每翻一頁記一行（日期時間＋模式），隨上行進 repo
（usage/），當日用量以帳本為正典——重裝不再洗掉日額計數（v10 事故根因）。
② 手機螢幕回報：啟動先報任務範圍、轉換搜尋區域報區域名稱；開 Termux 終端
即顯示狀態橫幅（STATUS.txt）。③ state 搬到 ~/.phone591/state（安裝目錄外）。
（v10：蒐集範圍雲端化：換城市、設優先區、探測新城市都由 H 透過 repo
指令下達（mode=probe→H 回填 regionid→mode=scan city=…）。裝完這版不需再重裝。）

【前置】Termux 為 F-Droid 版（不是 Google Play 版）；Termux 省電設「無限制」；插充電器。

【安裝】在 Termux 內依序貼上（zip 用 Telegram 長按存檔，會落在「下載內容/Telegram」）：
  termux-setup-storage        # 彈窗按允許（裝過可跳）
  cd ~/storage/shared/Download/Telegram
  rm -rf 591relay && unzip -o 591relay-v11.zip
  cd 591relay
  bash install.sh             # 一鍵：檢查環境→裝依賴(python/git)→設排程→問 token

  會問兩個 token（螢幕不顯示，都存 Termux 私人目錄 ~/.phone591，SD 卡不留）：
  1) Telegram bot token：找 @BotFather → 傳 /token → 選 @h4ed_bot（裝過顯示「沿用」跳過）
  2) GitHub git token：H 給你的 github_pat_ 開頭那串（只能寫 591relay-drop repo）

【測試】關 WiFi、開行動數據後
  PHONE591_TARGET=2 bash run.sh
  成功＝群裡出現 591sale-….jsonl.gz ＋ 畫面出現「[push] 上行完成」，回報 H。

【日常】(排程採常駐 scheduler.py；重開機後打開一次 Termux 即自動續，
  或再跑一次 bash install.sh 也會重啟排程)
  每日 02:30 自動跑（約 45–75 分鐘，跑的時候螢幕可關、別關 Termux）。
  手動指定頁數（如冒煙 2 頁）優於 H 下的 target 指令，不會被蓋掉。
  跑完檔案自動走 GitHub 直送 H 收件匣，不必再手動轉傳；
  H 也能遠端下指令暫停/改頁數（開工前手機自動取指令）。
  手動補跑：cd ~/storage/shared/Download/Telegram/591relay && bash run.sh
  看 log：tail -20 out/cron.log；排程狀態：tail -5 out/sched.log；pgrep -f scheduler.py 有數字＝在跑

【紅線（腳本內建，別改）】
  日額 250 頁上限／目標 220、每分 3 頁、403 即熔斷 6→12→24→48 小時。
  必須用行動數據：跟家用 WiFi 同一支出口 IP（正被 591 標記中），
  兩邊加總會爆單 IP 安全線 250/日。

【停用】跟 H 說一聲即可（H 下 cmd mode=pause）；或整包資料夾刪掉，
  token 在 ~/.phone591/bot_token 與 ~/.phone591/git_token（要作廢去 BotFather / GitHub revoke）。

v12（12-26）：
- 591/網路掛死→自動重試3次（每次15秒）後乾淨退出，不再無限等
- 啟動顯示「出口IP」（看是行動網還是WiFi）
- 探測橫幅帶城市名（台南市區探測…）
- ^C 中斷會列收尾訊息，帳本無損

v13（12-26）：
- 城市探測可指定範圍：cmd 加 ridstart=/ridend=（找台南 rid 用）
- 新增 htmlprobe 模式：cmd mode=htmlprobe htmlurl=https://… → 原檔 gz 上行給 H 判讀
