WSL 預設 DNS（Windows host resolver 172.22.160.1）會間歇失效造成全域 name resolution 掛掉；公網 DNS 正常、無 root 改不了 resolv.conf。因應：curl 加 --doh-url https://1.1.1.1/dns-query（cnyes-news-search 腳本已內建 fallback）。通常幾分鐘後自行恢復。
§
盤中個股追蹤器（12/02 起由瑞昱改追光聖6442）：scripts/stock_track.py＋cron stock-track(31eb5ab94783,*/1 9-13,no_agent)。換股只改 macro/track_config.json（代碼/Yahoo symbol/MIS ex/買賣區門檻/新聞關鍵字）；推播閘門 macro/track_until.txt（ISO 過期靜音、改時間重武裝）；去重/狀態/ticks＝track_seen_6442.json、track_push_state_6442.json、track_ticks_6442_<date>.csv。配套通用腳本 stock_minutes.py(13:40 存檔)、stock_auction_log.py(13:24 撮合記錄)同讀設定檔；realtek_* 檔案保留為歷史。盤中無個股法人即時資料（證交所僅盤後公告個股法人）。
§
Yahoo 台股即時盤延遲 15-20 分（授權延遲）。真即時用證交所 MIS JSON：mis.twse.com.tw/stock/api/getStockInfo.jsp?ex_ch=tse_2379.tw&json=1&delay=0，需 Referer: mis.twse.com.tw/stock/fibest.jsp；欄位 y 昨收/o開/h/l z 最新/v 張數/b,a 買賣一/t 時間。realtek_track.py 已改用此源＋推播閘門(價動≥0.8%或狀態變或新聞才推，9分心跳)。
§
個股法人日報最快來源＝Yahoo股市 institutional-trading 頁，且它是伺服器端渲染——curl 抓 HTML 即可解析（免瀏覽器、免 JS）：按 <li class="List(n)"> 切列取 span 序列[名稱,買進,賣出,淨額,連N買(累計)]，剝 tag 後 regex 資料時間。condition_watch.py 已內建 yahoo_inst()＋check 型別 foreign_net_today/tuit_net_today/dealer_net_today/inst_net_today（單位張、可負、資料日期≠今日回 None，op 含 <=），上市上櫃通用，實測 ~15 點前已到數。官方 T86/MI_0045/webquery 端點 404 或 DNS 掛；blave/nstock/tradingnote 快取常滯後 2-6 天。
§
瑞昱11/30收盤撮合(3620張/42%)檢核定案：外資+1397張連4買、投信-1311張連8賣(45日最重)、自營+153；散戶全日毛額買上限=量-法人毛額買≈1719張<撮合量→買盤必屬法人；MSCI被動賣假設不成立。12/1驗證門檻(助理自訂):量回3000-5000張且收>736=一次性調檔；>8000張且破721=投信調節未結束。
§
台股收盤競價13:25-13:30僅揭露模擬成交價+模擬5檔價量(約15秒一次)，13:30撮合後不留逐筆、不揭露買賣方；法人日報為全日淨額無時段資訊→撮合參與者身分公開資料不可得。使用者曾以此挑戰『被吸收』結論，回覆需機制+算術收斂並標明資訊邊界。
§
1201A 回測資料庫：data/market_data.db（SQLite），腳本 scripts/market_db.py（backfill|sync|status），說明 data/README_1201A.md。Cron：1201A-db-tw 14:10＋1201A-db-us 09:10 週一至五（no_agent script-only，deliver local）。邊界：Yahoo 1m 僅回看~8天故逐日累計；台指期貨免費源（TAIFEX OpenAPI 免金鑰但零參數、舊HTML端點忽略date參數會污染資料）無歷史/分鐘級，fut_daily 自 2026-11-30 累計；櫃買指數用 006208.TW 代理。