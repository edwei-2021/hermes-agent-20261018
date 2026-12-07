WSL 預設 DNS（Windows host resolver 172.22.160.1）會間歇失效造成全域 name resolution 掛掉；公網 DNS 正常、無 root 改不了 resolv.conf。因應：curl 加 --doh-url https://1.1.1.1/dns-query（cnyes-news-search 腳本已內建 fallback）。通常幾分鐘後自行恢復。
§
盤中個股追蹤器（12/02 起多檔版）：scripts/stock_track.py＋cron stock-track(31eb5ab94783,*/1 9-13,no_agent)。股票清單讀 macro/track_config.json {"stocks":[code/name/yahoo/ex(tse|otc)/buy_zone/confirm/sell_zone/news_zh/news_en]}，現行＝2379/2330/3324/6442；換股只改此檔。推播：任一檔價動≥0.8%/狀態變/新訊→推整則，否則9分心跳；截止 macro/track_until.txt（過期靜音），cron stock-track-arm(9ea3dd8f7fe3,30 8 * * 1-5,no_agent) 每日自動跑 arm_track.py 寫當日13:35 武裝（永久排程，勿再當一次性）。12/03-04 曾因舊一次性武裝失效斷 tick；MIS 逗號多檔無效須逐檔；上櫃 ex=otc 同端點可用（trade.z fallback）。ticks/撮合/分時均逐檔 track_*_<code>_<date> 檔。盤中無個股法人即時資料。
§
Yahoo 台股即時盤延遲 15-20 分（授權延遲）。真即時用證交所 MIS JSON：mis.twse.com.tw/stock/api/getStockInfo.jsp?ex_ch=tse_2379.tw&json=1&delay=0，需 Referer: mis.twse.com.tw/stock/fibest.jsp；欄位 y 昨收/o開/h/l z 最新/v＝千股(非張！3136→313.6萬股)/b,a 買賣一/t 時間。realtek_track.py 已改用此源＋推播閘門(價動≥0.8%或狀態變或新聞才推，9分心跳)。
§
個股法人日報最快源＝Yahoo institutional-trading 頁（伺服器端渲染，curl HTML 可解析）；condition_watch.py 內建 yahoo_inst()＋check 型別 foreign/tuit/dealer/inst_net_today（單位張、可負、資料日≠今日回 None）。實測 ~15 點前到數；官方 T86/MI_0045 端點 404/DNS 掛，blave/nstock 快取滯後2-6天。
§
台股收盤競價13:25-13:30單價撮合：僅揭露模擬價＋模擬5檔(～15秒)，13:30後不留逐筆不揭露買賣方；法人日報＝全日淨額→撮合參與者不可得（11/30瑞昱3,616張案：買盤必屬法人、MSCI被動賣不成立）。競價量估算＝MIS全日(v千股,13:30值)－Yahoo盤中5m加總（Yahoo 13:30棒量=0）。
§
1201A 回測資料庫：data/market_data.db（SQLite），說明 data/README_1201A.md，腳本 scripts/market_db.py。Cron：1201A-db-tw 14:10＋1201A-db-us 09:10 週一至五（script-only，local）。邊界：Yahoo 1m 僅回看~8天；台指期貨免費源無歷史/分鐘級，fut_daily 自2026-11-30累計；櫃買指數用 006208.TW 代理。法人數據不在庫(存 macro/inst_*.json)。
§
1206A 加密貨幣（12/06起長跑，說停才停）：scripts/crypto_report.py＋cron 66ccdc42e9b1(*/5,no_agent,origin)。閘門：距上次推播基準|Δ|≥0.5%→立即推（註明基準價）且基準重設；未觸發靜音，連續4次≈20分心跳但基準不重設（累計偏離續測，狀態 macro/crypto_push_state.json）。截止 macro/crypto_until.txt＝2030。動能讀 crypto_hist.json 時間戳視窗；MA源 Binance klines；全同向才給方向。