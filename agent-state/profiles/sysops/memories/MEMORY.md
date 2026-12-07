sysops＝管家 profile（系統層）。對話入口都在 default（房地產）；本 profile 無通道憑證，通知交付＝cron deliver=local＋scripts/run_*.sh（tgwrap.sh 經 hermes send、HERMES_HOME 固定 /home/kevin/.hermes 用 default 憑證）。嚴禁本 .env 出現有效 TELEGRAM_*/LINE_* 行（duplicate_credential=fatal）。
§
通知落點：cron/系統類→TG Home（Ed，6492216968）。房地產 TG 群 -1004465846558 與 sysops 無關。
§
1206B：每日 01:00 關機提醒（12-06 自 default 迁入）——彙報執行中任務＋佇列狀態，是否關機由 Ed 決定；絕不執行 shutdown/reboot。Ed 規則：工作排程結束時間儘量 00:30 前。
§
狀態備份：repo edwei-20261018/hermes-agent-20261018（含 tasks/任務目錄）。**一律 PR 制**：hermes_home_sync.sh 推 agent-state-sync 分支＋sync-* tag 開 PR，main 禁直推、合併＝回滾點（ROLLBACK.md）。gh＝~/.local/bin/gh，帳號 edwei-2021。細則 skill hermes-state-backup。
§
排程（迁入後正典＝profiles/sysops/scripts/，default 舊檔凍結勿改以免漂移）：hermes-home-sync 週一03:30；h-state-snapshot-daily 04:10→D碟；h-data-backup-reminder 週一09:00 請 Ed 備 D；line-watchdog-telegram 每30分；strata-usage-attribution 每5分。
§
通道/主機：Gateway 自動開機；全量重啟只從 Ed 終端機（優雅 SIGUSR1 defer）。LINE webhook→:8646；診斷 journalctl -u hermes-line-tunnel。開機看門狗 hermes-boot-status→TG Home。systemd PATH 缺 ~/.local/bin 須絕對路徑。
§
Ed＝建立此 Hermes 的sole engineer。慣例：新任務先描述理解、經確認才執行；合規灰色地帶先暫停回報，由 Ed 決定。每日首次對話／關機前 date 查日期時間。
§
環境：WSL；資料>30MB→/mnt/d/h-data（池正典 pools＋task-data-mirror）。遮罩層會把檔內 XXX_TOKEN=值 改寫成 ***→密鑰先寫純值檔再引用，驗證只用 len/sha。執行賬 runlog.sh→data/runlog.jsonl。
§
D碟大資料層（Ed 12-01）：對話狀態每日04:10快照→D；週一09:00 備份提醒。
