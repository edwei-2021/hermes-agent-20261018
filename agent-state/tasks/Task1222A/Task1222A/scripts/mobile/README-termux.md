# Termux 安裝（Android，第一版）

1. 裝 Termux：**用 F-Droid 版，不裝 Google Play 版**（Play 版背景排程已被閹）。
   https://f-droid.org/packages/com.termux/
2. Termux 內執行：
   termux-change-repo   # 選一個鏡像即可
   pkg update
   pkg install termux-api
   termux-wake-lock     # 免打擾模式也請加白名單，防省電殺行程
3. 把 `phone_591_sale.py` 傳到手機（Telegram 存檔或 USB），放到 ~/ 後：
   mkdir -p ~/.phone591
   # 向 BotFather 要 @h4ed_bot 的 token（BotFather → /token），寫進純值檔：
   echo '<貼上token>' > ~/.phone591/bot_token
   chmod 600 ~/.phone591/bot_token
4. 試跑（先 2 頁驗證鏈路，紅線不因此放寬——手動 Ctrl+C 即可）：
   python phone_591_sale.py
   正常會看到「p1 off=0 …」「交件成功 → TG …」，群組裡出現 gz 檔。
5. 每日排程（02:30 跑，錯開本機 03:00 信義）：
   pkg install cronie termux-services
   sv-enable crond
   crontab -e   # 加入：
   30 2 * * * cd ~ && python phone_591_sale.py >> ~/591relay/cron.log 2>&1
6. 注意：
   - 只跑 4G/5G 或另一支線路的 IP 才有分流意義；共用家用 WiFi 同一出口 IP
     等於疊加額度，**會被標**（兩邊合計就爆 250）。請用行動數據跑。
   - 換基地台 IP 常變屬正常；熔斷計數存 ~/.phone591/state.json，手動重置＝
     人工權限，請 Ed 決定。
   - 每日結果自報：pages 欄會進 metadata，本機收件後對帳。
