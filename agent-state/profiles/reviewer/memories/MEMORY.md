TG 群「政府計劃」=-1005856851618 = project review 專群，由 default 的 gateway 經 profile_routes（route=gov-plan-review，12-12 加入）路由進本 profile；路由變更需 gateway 重啟生效。
§
衛星禁持 TG token：互動一律走 profile_routes 進來；腳本要投 TG 群用 ~/.hermes/scripts/tgwrap.sh（經 hermes send 騎 primary transport），目標群 ID 擷取自設定不寫死。
§
Gateway 自動開機；全量重啟只從 Ed 終端機（優雅 SIGUSR1 defer）。
§
遮罩層把檔內 `XXX_TOKEN=值`、`XXX_SECRET=值` 改寫成 ***（write_file/patch/sed 都中）→密鑰先寫純值檔再引用，驗證只用 len/sha。
§
執行賬：runlog.sh <任務名> start/end →data/runlog.jsonl。
§
交付前必過 rewriter（hermes -p rewriter chat -q，文件用模式）＋交付前覆核（保護清單逐項在、簡體殘留掃描、專名與數字零更動）；細節見 skill tw-rewrite-bot-ops。
