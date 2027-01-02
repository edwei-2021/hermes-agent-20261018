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
  if [[ -n "${LAST_TS:-}" ]] && (( NOW - LAST_TS < COOLDOWN )) && [[ "${REDIAL_ED_OK:-0}" != "1" ]]; then
    REM=$(( (COOLDOWN - (NOW - LAST_TS)) / 60 ))
    echo "跳過重撥：$REM 分鐘前（reason=$LAST_REASON）已耗掉本季配額，冷卻剩 ${REM} 分鐘 → 依規則轉人工（Ed 同意時用 REDIAL_ED_OK=1 覆寫，Ed 01-02 令）"
    exit 3
  fi
fi

# Ed 01-02 權限分層（最終版）：
#  ① Ed 下令重撥（REDIAL_ED_OK=1 或 APPROVED_SAMEIP=1）→ 馬上撥，不等任何窗。
#  ② H 自行重撥（額度/被擋觸發）→ 呼叫端須先等 10±3 分鐘窗才準撥（wd dial_at 排程）；
#     撥前撥後必查出口 IP，不管如何都要檢查。
#  ③ 自行重撥抽到同 IP → 上鎖＋回報 Ed；一切自行重撥停止，
#     唯一鑰＝Ed 親口同意（REDIAL_ED_APPROVED_SAMEIP=1）→ 解鎖【立即撥，不再等】。
if [[ "$MODE" != "dry" && -f "$STATE" ]]; then
  LOCKED=$(sed -n '3p' "$STATE" 2>/dev/null | tr -d '[:space:]')
  NEXT_OK=$(sed -n '2p' "$STATE" 2>/dev/null | tr -dc '0-9')
  if [[ "$LOCKED" == "LOCK" ]]; then
    if [[ "${REDIAL_ED_APPROVED_SAMEIP:-0}" == "1" ]]; then
      TMP=$(sed '3s/.*/0/' "$STATE"); printf '%s\n' "$TMP" > "$STATE"
      echo "Ed 親口同意（APPROVED_SAMEIP=1）→ 解鎖，立即撥不等窗"
    else
      echo "拒絕撥號：前次抽到同 IP→已上鎖，自行重撥全部停止，待 Ed 同意（同意后：REDIAL_ED_APPROVED_SAMEIP=1 $0 <reason> 立即撥）"
      exit 3
    fi
  fi
  # 罰窗只约束自行撥；Ed 下令的撥不動等（「我叫你撥，你就馬上撥」）
  if [[ "${REDIAL_ED_OK:-0}" != "1" && "${REDIAL_ED_APPROVED_SAMEIP:-0}" != "1" ]] && [[ -n "$NEXT_OK" && "$NEXT_OK" != "0" ]] && (( NOW < NEXT_OK )); then
    echo "跳過重撥：自行重撥須等滿 10±3 分窗（等舊位址回池），剩 $(( (NEXT_OK - NOW + 59) / 60 )) 分鐘"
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
# 01-02 Ed 鐵令（打屁股案）：重撥抽回同 IP＝該 IP 禁繼續使用，且禁立即再撥——
# 處罰冷卻 10 分鐘±3 分鐘（隨機）後才準下一次重撥，等 ISP 把舊位址回池、提高抽到新 IP 機率。
if [[ -n "$NEW_IP" && "$NEW_IP" != "-" && "$NEW_IP" == "$OLD_IP" ]]; then
  PEN=$(( 600 + RANDOM % 361 - 180 ))
  printf '%s %s\n%s\nLOCK\n' "$NOW" "$REASON" "$(( NOW + PEN ))" > "$STATE"
  notify "⚠ FloatIP1 重撥無效：ISP 回同 IP $NEW_IP（reason=$REASON）｜$SITES — 已上鎖，自行重撥全停；等 Ed 說可以，解鎖後立即撥"
  echo "重撥無效（同 IP $NEW_IP）→ LOCK 待 Ed 同意（處罰窗 ${PEN}s）" >&2
  exit 5
fi
printf '%s %s\n0\n0\n' "$NOW" "$REASON" > "$STATE"   # 撥到真的新 IP＝清罰窗與鎖
msg="FloatIP1 換 IP（reason=$REASON）：$OLD_IP → $NEW_IP｜$SITES"
notify "$msg"
# 雙站全滅＝不是換 IP 能解（黑洞在 IP 之上的機率低但發生過）→ 特殊警報、停手
if echo "$SITES" | grep -Eq '(591|SINYI)=(403|429|ERR)' && echo "$SITES" | grep -Eq '591=(403|429|ERR)' && echo "$SITES" | grep -Eq 'SINYI=(403|429|ERR)'; then
  notify "⚠ 換 IP 後雙站仍擋（$NEW_IP｜$SITES）——重撥配額已耗，停手待人工"
  echo "$msg；雙站仍擋" >&2; exit 4
fi
echo "$msg"; exit 0
