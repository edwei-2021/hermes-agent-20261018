#!/usr/bin/env bash
# LINE 通道健康看門狗：只在狀態「改變」時輸出告警文字，否則靜默（no_agent watchdog 模式：空 stdout = 不發訊息）
set -u
ENV_FILE="$HOME/.hermes/.env"
STATE_FILE="$HOME/.hermes/data/line-watchdog-state"
LAUTH=$(grep "^LINE_CHANNEL_ACCESS_TOKEN=" "$ENV_FILE" | cut -d= -f2-)
PUB=$(grep '^LINE_PUBLIC_URL=' "$ENV_FILE" | cut -d= -f2-)

codes=()
alerts=()

# 1) 服務存活
for svc in hermes-gateway hermes-line-tunnel; do
  if ! systemctl --user is-active -q "$svc.service" 2>/dev/null; then
    codes+=("SVC_DOWN_$svc"); alerts+=("服務 $svc 未在執行")
  fi
done

# 2) LINE API + 月度額度（同時驗證 token 與對外網路）
quota_json=$(curl -s -m 10 -H "Authorization: Bearer $LAUTH" https://api.line.me/v2/bot/message/quota)
cons_json=$(curl -s -m 10 -H "Authorization: Bearer $LAUTH" https://api.line.me/v2/bot/message/quota/consumption)
if ! echo "$quota_json" | grep -q '"value"'; then
  codes+=("API_FAIL"); alerts+=("LINE API 不可達或 token 失效")
else
  total=$(echo "$quota_json" | sed 's/.*"value":\([0-9]*\).*/\1/')
  used=$(echo "$cons_json" | sed 's/.*"totalUsage":\([0-9]*\).*/\1/')
  remain=$(( total - used ))
  if [ "$remain" -le 0 ]; then
    codes+=("QUOTA_EXHAUSTED"); alerts+=("LINE 月度額度已用盡（$used/$total），主動推播被封鎖至下月重置")
  elif [ "$remain" -le 20 ]; then
    codes+=("QUOTA_LOW"); alerts+=("LINE 月度額度即將用盡（剩 $remain/$total）")
  fi
fi

# 3) webhook endpoint 是否啟用
wh_json=$(curl -s -m 10 -H "Authorization: Bearer $LAUTH" https://api.line.me/v2/bot/channel/webhook/endpoint)
if ! echo "$wh_json" | grep -q '"active":true'; then
  codes+=("WEBHOOK_INACTIVE"); alerts+=("LINE webhook endpoint 未啟用或遺失")
fi

# 4) 隧道端到端健康（經公網 URL 打進 adapter）
if [ -n "$PUB" ]; then
  hc=$(curl -s -o /dev/null -w '%{http_code}' -m 15 "$PUB/line/webhook/health")
  if [ "$hc" != "200" ]; then
    codes+=("TUNNEL_DOWN"); alerts+=("公網隧道不可達（$PUB health=$hc）")
  fi
else
  codes+=("NO_PUB_URL"); alerts+=("LINE_PUBLIC_URL 未設定")
fi

mkdir -p "$(dirname "$STATE_FILE")"
prev=$(cat "$STATE_FILE" 2>/dev/null || true)
sig=$(printf '%s\n' "${codes[@]}" | sort | tr '\n' ',')

# 狀態未變 → 靜默，不重複轟炸
if [ "$sig" = "$prev" ]; then
  exit 0
fi
echo -n "$sig" > "$STATE_FILE"

if [ -z "$sig" ]; then
  echo "✅ LINE 通道看門狗：已恢復正常（$(date '+%m-%d %H:%M')）"
else
  echo "⚠️ LINE 通道看門狗告警（$(date '+%m-%d %H:%M')）："
  for a in "${alerts[@]}"; do echo "- $a"; done
  echo "Telegram 為備援管道；排查：journalctl --user -u hermes-line-tunnel"
fi
