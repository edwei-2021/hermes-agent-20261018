# 03 任務2 法拍每日掃描（scanloop＋auction-daily-scan）
## 目標
法院行政區網站每日全量法拍掃描：新開拍/變更/價格調整入池，供任務3B 與法拍追蹤/watchdog 使用。

## 現況
- scanloop-tick（cron c8cf606bddd2，每5分，default）**ACTIVE**＝循環掃描引擎心跳（狀態機、補掃、新任務插隊讓路、dense 模式；細則 skill scanloop-engine）
- scanner profile auction-daily-scan（5ed9fa594909，19:00）**已 PAUSED**（恢復同法見多Bot 正典：deliver local＋tgwrap）
- 門牌定位庫正典：/mnt/d/h-data/geo/door.db（法拍地址→座標；tw-auction-property-scan skill）
- 12-14 01:30 查崗曾有 ws_probe／session_admissions 佇列機制（讓路設計的證據點）

## 口徑與規則（必須保留）
- 法拍資料源：法院行政區網站（司法院法拍屋行情）逐區掃描；每區總價/每坪×點交前折扣欄位（備份 env_1122 四檔制，~/purchase/）
- 法拍地址常不全（段號/鄉鎮舊字），定位要過 door.db＋向外驗證三源（座標教訓 11-13）
- 拍定/承受之類終態 → 須問 Ed 是否停追（不得自動退追）

## 交付
法拍池（供 3B 輸入）＋TG 房地產群掃描摘要

## 對新系統的要求
1. scanloop 的「讓路／插隊／狀態機收尾（崩潰也要收尾）」語意完整保留進 L2 排程層規格
2. 掃描抓取全經 L0；法院站與 591 不同桶、各自預算
3. door.db 屬 L1 資產原樣遷移；座標三源定錨規則入 L5
4. 每個掃描任務在系統層是「工單」：邊界、重試、幂等、斷點續跑明確

## 未決
- auction-daily-scan 現況是暫停中——重建前是否需要最後一次全量掃描補齊池，請 Ed 定
