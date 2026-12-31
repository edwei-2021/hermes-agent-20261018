Ed 鐵律：更新任何檔案前，先從盤上「Ed 修改好的最新版本」開始（git pull＋重讀檔案＋sha 核對），絕不用記憶舊版覆蓋他的修改。
§
profile config.yaml 不能用 patch 改（安全擋）；用 `HERMES_HOME=~/.hermes/profiles/<p> hermes config set KEY VAL`，首次呼叫可能 >60s，給足 timeout。
§
auxiliary.vision.timeout 已設 1200（Ed：Strata vision 是 XHigh 模式，300s 會 timeout）。
§
電郵鐵律（Ed 2026-12-29）：twsac.assistant@twsac.org 未經 Ed 明確下令，絕不可發信或回信；Ed 下令發/回信時，即使未指定，一律 Cc jean.cheng@twsac.org、Bcc ed.wei.2021@gmail.com。帳號設定：himalaya 帳號 twsac（v3.0.0 用 `message send`＋`-m` 選匣，寄件 twsac.assistant@twsac.org）。
§
TWSAC 發信黑名單（2026-12-30）：mail.twsac.org 寄件 IP 220.135.85.69 為 HiNet 浮動 IP，被 Spamhaus SBL+XBL 列入，O365 收件域拒收 550 5.7.1（30 封邀請已退 8 封）；根治需改走 SMTP relay，Ed 尚未決定。修復前不建議直接從 twsac.org 群發。
§
信箱監視：cron job `twsac-inbox-watch`（每 30 分，no_agent，腳本 scripts/inbox_monitor.py，基線 ~/Contacts/staging/reply_seen.txt）有新回信/退信才報到名片群；未經 Ed 指示絕不回信。
§
本機無 dig/nslookup/whois：DNS 查詢用 curl https://dns.google/resolve?name=X&type=Y 或 python socket.getaddrinfo（DNSBL 查名亦可，Hinet 動態 IP 的 PTR 即 hinet-ip.hinet.net）。