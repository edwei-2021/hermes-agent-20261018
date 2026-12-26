WSL 預設 DNS（Windows host resolver 172.22.160.1）會間歇失效造成全域 name resolution 掛掉；公網 DNS 正常、無 root 改不了 resolv.conf。因應：curl 加 --doh-url https://1.1.1.1/dns-query（cnyes-news-search 腳本已內建 fallback）。通常幾分鐘後自行恢復。
§
盤中個股追蹤器（12/02 起多檔版）：scripts/stock_track.py＋cron stock-track(31eb5ab94783,*/1 9-13,no_agent)——12/17用戶指示暫停，含 stock-track-arm(9ea3dd8f7fe3)一併paused（說恢復才resume）。股票清單讀 macro/track_config.json {"stocks":[code/name/yahoo/ex(tse|otc)/buy_zone/confirm/sell_zone/news_zh/news_en]}；換股只改此檔。推播：任一檔價動≥0.8%/狀態變/新訊→推整則，否則9分心跳；截止 macro/track_until.txt，arm_track.py 寫當日13:35武裝。分時存檔(13:40)/競價log(13:24)為local靜音未停。MIS 逗號多檔無效須逐檔；上櫃 ex=otc 同端點可用。盤中無個股法人即時資料。
§
Yahoo 台股即時盤延遲 15-20 分（授權延遲）。真即時用證交所 MIS JSON：mis.twse.com.tw/stock/api/getStockInfo.jsp?ex_ch=tse_2379.tw&json=1&delay=0，需 Referer: mis.twse.com.tw/stock/fibest.jsp；欄位 y 昨收/z 最新/v 千股(非張)/b,a 買賣一。
§
個股法人日報最快源＝Yahoo institutional-trading 頁（伺服器端渲染，curl HTML 可解析）；condition_watch.py 內建 yahoo_inst()＋check 型別 foreign/tuit/dealer/inst_net_today（單位張、可負、資料日≠今日回 None）。實測 ~15 點前到數；官方 T86/MI_0045 端點 404，blave/nstock 落後2-6天。
§
台股收盤競價13:25-13:30單價撮合：僅揭露模擬價＋模擬5檔(～15秒)，13:30後不留逐筆不揭露買賣方；法人日報＝全日淨額→撮合參與者不可得。競價量估算＝MIS全日v－Yahoo 5m加總。
§
1201A 回測資料庫：data/market_data.db（SQLite），說明 data/README_1201A.md，腳本 scripts/market_db.py。Cron：1201A-db-tw 14:10＋1201A-db-us 09:10 週一至五（script-only，local）。資料邊界見 README_1201A.md。法人數據不在庫(存 macro/inst_*.json)。
§
1206A 加密貨幣（12/06起長跑，說停才停）：scripts/crypto_report.py＋cron 66ccdc42e9b1(*/5,no_agent,origin)。閘門：距基準|Δ|≥0.5%→推播且基準重設；否則靜音，連20分心跳(不重設基準，狀態 macro/crypto_push_state.json)。截止 macro/crypto_until.txt＝2030。動能讀 crypto_hist.json 時間戳視窗；MA源 Binance klines；全同向才給方向。
§
美股盤中追蹤（12/23改版＝每10分＋未來2小時走向）:scripts/us_track.py＋cron us-track-evening(4ec032d5ef4b,*/10 21-23週一~五)／us-track-latenight(1ce4061a4a25,*/10 0-5週二~六)均no_agent。盤中每10分推整份清單，每檔「未來2小時」＝VWAP/30分/RSI14(5m)/破開盤區/當日強弱透明投票（≥2偏多、≤-2偏空、否則盤整）＋爆漲反轉-2票（前一日≥5%，12/25生效）；缺口僅展示0票——回測證明缺口反彈/暴跌反抽票有害勿重建為計票。清單macro/us_track_config.json 21檔（12/23用戶指定焦點清單，舊10檔備份.bak_1223）。無事件閘門無新聞（用戶要求）；盤外空輸出靜音，收盤偵測＝K棒過時(支援13:00 ET提前收盤)自判含DST。ticks csv照存。
§
警報設計教訓(12/09用戶糾正):上櫃放空僅下午盤可下單→盤中高點回落類上午信號對放空當沖不可執行(跌段發生在可下單時段前段時,下午只剩30分,回補機會已失)。放空類警報須以『下單時段內仍能獲利回補』為前提。力旺3529每小時放空檢核已刪除勿重建。