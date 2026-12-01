---
name: scanloop-engine
description: "跑循環掃描引擎：狀態、補掃、新任務插隊讓路、dense、設定。"
---

## When to Use
使用者問循環掃描狀態/進度、要補掃或插隊、要改排程規則、或你要開一個會跑很久的手動任務（讓路機制自動生效但要確認 runlog 有收口）時。

# 循環掃描引擎 v1.6（scanloop）

正典：`~/.hermes/scripts/scanloop/loop.py` ＋ `config.json`；狀態常駐 `~/.hermes/data/scanloop/state.json`（非 scratch，重開機續跑）。cron `scanloop-tick` 每 10 分鐘 no-agent 執行 `tick.sh`（default profile，deliver local）。摘要→TG Home via `notify.sh`。

## 加速 v1.8（Ed 11-22 定案）：5 分鐘一拍＋三站並行
每主機一槽（st["running"]={host:entry}，舊單槽自動 migrate）；同主機同時僅一支，591/信義/toestore 可同時各一支。週掃門槛＝日掃佇列清空（各站可並行一支週掃）。weekday 釘選為硬性（違者當日 skip）。task_max_secs=4h（權狀掃描 3h 被砍兩次後放寬）。tick cron=every 5m。實測：sale_tnn@591 ＋ s_hsinchu@sinyi 同拍起跑 OK。

## 覆蓋 v1.7（Ed 11-22）：房地產全品×台北市・高雄市・台南市・新竹縣市
法拍 au_*8（五市鏈）；591租：r_t5a 台北30h、r_kh 高雄44h、r_tnn 台南週 wd0、r_hsinchu 新竹市縣週（rent_scan_v3.py）；591售：sale_kh 44h、sale_tnn/sale_tpe/sale_hsinchu 週（sale_scan.py）；信義：s_tpe 30h、s_kh 44h、s_tnn/s_hsinchu 週。嘉義不入。

## 591 關鍵參數（實測錨定 11-22）
- sale BFF `bff-house.591.com.tw/v1/web/sale/list` regionid：台北1、新竹市4、新竹縣5、台南15、高雄17（2=基隆、3=新北、6=桃園、7=苗栗、13=嘉義縣）；回傳 key=`data.house_list`。
- rent BFF `bff-house.591.com.tw/v3/web/rent/list?timestamp=<ms>&regionid=N&group=0&page=P&firstRow=30*P&shType=list&sort=1`——**firstRow 是無窮滾動 offset（=已載入件數 30*page）**，固定 30 會每頁回同一批（實測教訓 11-22）；城市級免 sid，回傳 `data.items`（address「鎮市區-路段」、price_per、area_name、layoutStr）。SSR 列表頁已無 section sid。
- 腳本：`~/Task3/scripts/tsmc5/rent_scan_v3.py`（正典輸出 ~/Task3/data/rentpool/rent_v3_{市}.jsonl 增量 append）、`sale_scan.py`（~/Task3/data/salepool/{市}.jsonl，價格帶 0-1萬萬 6 檔）。

## 規則要點
- 開機驅動：每日 4AM 日界；當日 4AM 後從未執行即跑；跑完當日到期任務→休眠＋一則摘要。
- 到期制：每任務 `interval_h`（台北租/信義北 30h、高雄 44h、週掃 160h＋weekday）；法拍鏈 23h。
- 591↔信義城市配對背靠背；週掃只在日掃清空後跑（日內錯峰）、週一台南/週二嘉義市/週三嘉義縣/週四新竹。
- dense 觸發：手動要求／首次抓源／逾期超目標 12h（例台北 36h 目標→>48h）。⚠SCANLOOP_DENSE=1 已傳入 env，各掃描腳本尚未讀它調節拍（Phase B）。
- 節拍護欄：單主機 0.8 req/s、日閘 591 24k/信義 12k/toestore 15k、同主機僅一支腳本、法拍公告PDF每日1次。
- 池只更新不刪；連續失敗3次跳過並在摘要註記；runlog 照記。

## 收輪規則 v2.0（Ed 11-23，取代隔日即廢的 AUTO-WAKE v1.9）
一日只需一輪完整的：一輪＝對任務清單從頭到尾的一趟，跨整個白天——引擎在輪內不因為佇列暫時清空就收輪，只要還有任務的 next-due（last_success+interval）落在今日（隔天 4AM 滾動界線前），就保持清醒等它到期接掃；今日該掃的全部結算完才 dormant＋摘要。dormant 後當日絕不再起新輪（即使之後才有任務跨過間隔，留給明日那輪攔，目標間隔 23/30/44h 下陳舊度仍會落在 36/48h 目標內）；手動 `wake`/`more` 是 Ed 特別指令的例外。勿再實作「休眠中偵測逾期自動醒來」——已被 Ed 明確駁回。

## 新任務插隊讓路
任何手動任務進行中→循環「完成當前任務、記錄進度、延後佇列」；任務結束自動續跑本輪未執行部分。偵測來源：
1. `loop.py busy "任務名"` 標記檔（12h 自動失效、24h 內可手動 `idle` 解）
2. runlog.jsonl 未收口的 start（8h 內、task 不以 scanloop 開頭）——主 bot 每任務照慣例 runlog start/end 即自動讓路，不需手動標。
日誌 `~/.hermes/data/scanloop/paused.log`（PAUSE/RESUME）。

## 指令
```bash
python3 ~/.hermes/scripts/scanloop/loop.py status        # 佇列+新舊度+paused_for
python3 ~/.hermes/scripts/scanloop/loop.py tick          # 手動觸發一拍
python3 ~/.hermes/scripts/scanloop/loop.py wake [id..]   # 補掃（單日含自動最多3輪）
python3 ~/.hermes/scripts/scanloop/loop.py more all      # 全部重排到期
python3 ~/.hermes/scripts/scanloop/loop.py busy "名稱" / idle
```

## 陷阱
- 用 pkill -f / ps|grep|xargs kill 停掃描腳本：pattern 會匹配到自己這支 shell 的 command line（命令列含相同腳本名＝自我匹配），整條複合指令中途 SIGTERM（exit -15）且後面的 patch/啟動被靜默跳過、看似成功。正解＝先只列 PID（grep 用括號字符類避開自我匹配＋核對 argv 實際格式，底線與空格要寫對）、下一個 call 再按 PID kill，kill 與後續動作絕不鏈在同一條指令。
- 長掃中途要停：kill 後必查剩餘程序數＝0 才算停；背景鏈（fetch && report）的 wrapper 死了 python 子程序可能仍活。
- 任務死掉無 rcfile→finish 記 rc=-9 算一次失敗（正常完成會寫 `<log>.rc`）。
- 被手動中斷的任務 last_success 不更新，下一拍自動重跑該任務（腳本皆增量式，只補缺口）。
- 搬任務到 config 時 cmd 內勿用 scratch 路徑（重開機即丟）；正典輸出走 ~/Task3/data/… ＋ cp 到 rentpool。
- scanner profile 的 auction-daily-scan(5ed9fa594909)、sinyi-pool-daily(07d6315a0f92) 已暫停（遷入循環）；勿誤 resume 造成雙掃。
- 法拍深度分析前先 JOIN 本地池：~/.hermes/data/auction_{rights,area,landuse,notice,txn}.jsonl（au_rights 权利rrange 最完整；au_area 常整批 fetch_failed＝額度日，腳本只重試失敗件會逐日補齊）；勿未查池就燒 ToEstate 額度重掃（1122L 教訓 11-23）。
- 驗證 cron 醒著：`hermes cron runs scanloop-tick`。catch-up off：關機期間 tick 全跳，靠開機驅動補。