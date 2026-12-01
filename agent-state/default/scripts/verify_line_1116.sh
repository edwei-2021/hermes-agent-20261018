#!/usr/bin/env bash
# gateway 重啟後驗證 LINE webhook/push 並直接通知 Ed 的 LINE
LOG=/home/kevin/.hermes/logs/line_reload_verify.log
T=$(cat /home/kevin/.hermes/cache/scratch/lt_ok.txt)
U=$(grep '^LINE_PUBLIC_URL=' /home/kevin/.hermes/.env | cut -d= -f2)
echo "=== verify start $(date '+%T') ===" >> "$LOG"
sleep 70
ok=0
for i in 1 2 3 4 5; do
  R=$(curl -s -m 20 -X POST https://api.line.me/v2/bot/channel/webhook/test -H "Authorization: Bearer $T" -H "Content-Type: application/json" -d "{\"endpoint\":\"$U/line/webhook\",\"text\":\"webhook post-reload verify\"}")
  echo "attempt $i: $R" >> "$LOG"
  echo "$R" | grep -q '"success":true' && { ok=1; break; }
  sleep 15
done
if [ "$ok" = 1 ]; then
  curl -s -m 15 -X POST https://api.line.me/v2/bot/message/push -H "Authorization: Bearer $T" -H "Content-Type: application/json" -d '{"to":"U509b2abc1ac5a15e89771018ef8d5568","messages":[{"type":"text","text":"Hermes LINE 频道修复完成：新 token/secret 已生效，webhook 已从别人的 Vercel 改回我们的隧道，收送双向验证通过。在这边回我一句测试即可。"}]}' >> "$LOG"
  echo "push sent $(date '+%T')" >> "$LOG"
else
  curl -s -m 15 -X POST https://api.line.me/v2/bot/message/push -H "Authorization: Bearer $T" -H "Content-Type: application/json" -d '{"to":"U509b2abc1ac5a15e89771018ef8d5568","messages":[{"type":"text","text":"Hermes LINE 修复警报：重启后 webhook 验证仍失败，详情见 line_reload_verify.log，请查 Telegram 上的 H。"}]}' >> "$LOG"
  echo "fail-alert sent $(date '+%T')" >> "$LOG"
fi
rm -f /home/kevin/.hermes/cache/scratch/lt_ok.txt /home/kevin/.hermes/cache/scratch/lsec_ok.txt /home/kevin/.hermes/cache/scratch/fix_line_env.py /home/kevin/.hermes/cache/scratch/fix_line_env2.py /home/kevin/.hermes/cache/scratch/inspect_secret.py /home/kevin/.hermes/cache/scratch/inspect2.py
