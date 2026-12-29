#!/usr/bin/env bash
# L0 出口被 591∕信義攔住 → 重撥 FloatIP1 換 IP「一次」（Ed 12-28 准）。
# 設計：一次＝事件配額——全域冷卻 6 小時（频繁換 IP 本身是指紋風險＋配額即 Ed 的「一次」）；
#       撥完必探兩站並回報 TG Home；換 IP 後雙站仍擋 → 不再撥，轉人工（配額已耗）。
# 用法：redial_floatip1_once.sh <reason> [dry]   （dry＝只探不撥、不動配額）
# 呼叫者：newtrack_daily_collect.sh 偵測 paused(403/429) 時；未來 watchdog 亦可同契約呼叫。
set -u
REASON="${1:?usage: $0 <reason> [dry]}"; MODE="${2:-}"
STATE=$HOME/.hermes/data/floatip1_redial_state
COOLDOWN=21600   # 6h：熔斷升檔節奏 6→12→24h 同基（Ed 12-28 定案），一次擋不住代表不是換 IP 能解
HERMES_BIN="${HERMES_BIN:-$HOME/.local/bin/hermes}"
TG="telegram:6492216968"
mkdir -p "$HOME/.hermes/data"

probe_sites() { python3 - <<'PY' 2>/dev/null
import requests
H={"User-Agent":"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
"Accept":"text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
"Accept-Language":"zh-TW,zh;q=0.9,en-US;q=0.8,en;q=0.7",
"Sec-Fetch-Dest":"document","Sec-Fetch-Mode":"navigate","Sec-Fetch-Site":"none"}
out=[]
for n,u in [("591","https://www.591.com.tw/"),("SINYI","https://www.sinyi.com.tw/")]:
    try:
        r=requests.get(u,headers=H,timeout=12); out.append(f"{n}={r.status_code}/{len(r.content)}")
    except Exception as e: out.append(f"{n}=ERR")
print(" ".join(out))
PY
}
probe_ip() { python3 - <<'PY' 2>/dev/null || echo "-"
import requests,re
H={"User-Agent":"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36","Accept":"application/json"}
try:
    m=re.search(r"\d+\.\d+\.\d+\.\d+",requests.get("https://api.ipify.org?format=json",headers=H,timeout=8).text)
    print(m.group(0) if m else "-")
except Exception: print("-")
PY
}
notify() { printf '%s' "$1" | HERMES_HOME=$HOME/.hermes "$HERMES_BIN" send -t "$TG" >/dev/null 2>&1 || true; }

NOW=$(date +%s)
if [[ "$MODE" != "dry" && -f "$STATE" ]]; then
  read -r LAST_TS LAST_REASON < "$STATE" 2>/dev/null || true
  if [[ -n "${LAST_TS:-}" ]] && (( NOW - LAST_TS < COOLDOWN )); then
    REM=$(( (COOLDOWN - (NOW - LAST_TS)) / 60 ))
    echo "跳過重撥：$REM 分鐘前（reason=$LAST_REASON）已耗掉本季配額，冷卻剩 ${REM} 分鐘 → 依規則轉人工"
    exit 3
  fi
fi

OLD_IP=$(probe_ip)
if [[ "$MODE" == "dry" ]]; then
  echo "[dry] 不撥。當前 IP=$OLD_IP 探站：$(probe_sites)"; exit 0
fi

if ! out=$(bash "$HOME/.hermes/scripts/redial_floatip1.sh" 2>&1); then
  msg="⚠ FloatIP1 重撥失敗（reason=$REASON，舊 IP=$OLD_IP）：$(echo "$out" | tail -1) → 轉人工"
  notify "$msg"; echo "$msg" >&2; exit 1
fi
NEW_IP=$(probe_ip)
SITES=$(probe_sites)
echo "$NOW $REASON" > "$STATE"
msg="FloatIP1 換 IP（reason=$REASON）：$OLD_IP → $NEW_IP｜$SITES"
notify "$msg"
# 雙站全滅＝不是換 IP 能解（黑洞在 IP 之上的機率低但發生過）→ 特殊警報、停手
if echo "$SITES" | grep -Eq '(591|SINYI)=(403|429|ERR)' && echo "$SITES" | grep -Eq '591=(403|429|ERR)' && echo "$SITES" | grep -Eq 'SINYI=(403|429|ERR)'; then
  notify "⚠ 換 IP 後雙站仍擋（$NEW_IP｜$SITES）——重撥配額已耗，停手待人工"
  echo "$msg；雙站仍擋" >&2; exit 4
fi
echo "$msg"; exit 0
