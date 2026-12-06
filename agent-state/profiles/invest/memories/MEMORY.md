WSL 預設 DNS（Windows host resolver 172.22.160.1）會間歇失效造成全域 name resolution 掛掉；公網 DNS 正常、無 root 改不了 resolv.conf。因應：curl 加 --doh-url https://1.1.1.1/dns-query（cnyes-news-search 腳本已內建 fallback）。通常幾分鐘後自行恢復。
§
盤中個股追蹤器（12/02 起多檔版）：scripts/stock_track.py＋cron stock-track(31eb5ab94783,*/1 9-13,no_agent)。股票清單讀 macro/track_config.json {"stocks":[code/name/yahoo/ex(tse|otc)/buy_zone/confirm/sell_zone/news_zh/news_en]}，現行＝2379/2330/3324/6442；換股只改此檔。推播：任一檔價動≥0.8%/狀態變/新訊→推整則，否則9分心跳；截止 macro/track_until.txt（過期靜音），cron stock-track-arm(9ea3dd8f7fe3,30 8 * * 1-5,no_agent) 每日自動跑 arm_track.py 寫當日13:35 武裝（永久排程，勿再當一次性）。12/03-04 曾因舊一次性武裝失效斷 tick；MIS 逗號多檔無效須逐檔；上櫃 ex=otc 同端點可用（trade.z fallback）。ticks/撮合/分時均逐檔 track_*_<code>_<date> 檔。盤中無個股法人即時資料。
§
Yahoo 台股即時盤延遲 15-20 分（授權延遲）。真即時用證交所 MIS JSON：mis.twse.com.tw/stock/api/getStockInfo.jsp?ex_ch=tse_2379.tw&json=1&delay=0，需 Referer: mis.twse.com.tw/stock/fibest.jsp；欄位 y 昨收/o開/h/l z 最新/v＝千股(非張！3136→313.6萬股)/b,a 買賣一/t 時間。realtek_track.py 已改用此源＋推播閘門(價動≥0.8%或狀態變或新聞才推，9分心跳)。
§
個股法人日報最快來源＝Yahoo股市 institutional-trading 頁，且它是伺服器端渲染——curl 抓 HTML 即可解析（免瀏覽器、免 JS）：按 <li class="List(n)"> 切列取 span 序列[名稱,買進,賣出,淨額,連N買(累計)]，剝 tag 後 regex 資料時間。condition_watch.py 已內建 yahoo_inst()＋check 型別 foreign_net_today/tuit_net_today/dealer_net_today/inst_net_today（單位張、可負、資料日期≠今日回 None，op 含 <=），上市上櫃通用，實測 ~15 點前已到數。官方 T86/MI_0045/webquery 端點 404 或 DNS 掛；blave/nstock/tradingnote 快取常滯後 2-6 天。
§
瑞昱11/30收盤撮合檢核定案：買盤必屬法人（散戶毛額買上限<撮合量），MSCI被動賣假設不成立；外資連買vs投信連賣拉鋸。
§
台股收盤競價13:25-13:30僅揭露模擬成交價+模擬5檔價量(約15秒一次)，13:30撮合後不留逐筆、不揭露買賣方；法人日報為全日淨額無時段資訊→撮合參與者身分公開資料不可得。使用者曾以此挑戰『被吸收』結論，回覆需機制+算術收斂並標明資訊邊界。
§
1201A 回測資料庫：data/market_data.db（SQLite，含 ghbt_* 表），腳本 scripts/market_db.py，說明 data/README_1201A.md。ghbt_*＝GitHub edwei-2021/taiwan-equity-backtest-data 快照併入(merge_ghbt.py 冪等，.zst 留 data/ghbt_snapshot/)：長史日線/量能/除息/掛牌退市/EPS 用 ghbt_（2004→未調整含退市，截止11/27，之後用 bars；Yahoo 量偏低、6442 Yahoo價已後復權×0.9856）。法人數據不在庫(存 macro/inst_*.json)。Cron：1201A-db-tw 14:10＋1201A-db-us 09:10 週一至五（no_agent script-only，deliver local）。邊界：Yahoo 1m 僅回看~8天故逐日累計；台指期貨免費源（TAIFEX OpenAPI 免金鑰但零參數、舊HTML端點忽略date參數會污染資料）無歷史/分鐘級，fut_daily 自 2026-11-30 累計；櫃買指數用 006208.TW 代理。