# 共同任務目錄

各共同任務的處理程序、資料、狀態都放這裡（與任務產出目錄 ~/HousePurchase、~/purchase 分開）。

## A-fab-geo — 共同任務A：台積電廠區界定域
- `fab_bounds.json` / `fab_anchors.json`：廠區 ±3km 四角範圍與錨點（正典副本；運作中路徑仍為 ~/.hermes/data/fab_bounds.json 與 ~/Task3）
- 距離基礎設施：door.db（/mnt/d/h-data/geo/ ＋ ~/hermes-backups/bigfiles/ 雙份）
- 詳細規則見 skill tw-property-listing-scan「台積電近距」章節

## B-netwatch — 共同任務B：網路外連監看（2026-11-02 起，先跑一週）
- scripts/netwatch.py：監看主程式（systemd user service: hermes-netwatch）
- scripts/update_zones.sh：CN/RU/KP 前綴週更新（hermes cron 每週日 04:00）
- allowlist.txt：Ed 開放的目的地白名單（預設空＝全禁止域違規即報）
- data/flows.db：逐日每目的地流量記錄
- logs/alerts.log：全部告警副本；logs/conns.log：新連線稽核
- 規則：outbound 往 CN/RU/KP → 立即告警（我方任務程序先中止等同意）；大量(5分鐘≥8MB)/連續(1小時≥30MB)/突發(60秒全介面≥25MB) → 回報；inbound 不受限；每日 22:00 摘要；告警只發 Telegram Home
- 已知覆蓋缺口：國別清單採 ipdeny（註冊表制）；CN 廠商的海外 CDN 節點（例：baidu 全球節點 103.235.x）可能被標非 CN 而漏判。如某目的地需精準把關，請告知加入白/黑名單（域名由我手動解析登記）
