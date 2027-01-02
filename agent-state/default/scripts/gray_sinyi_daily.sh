#!/usr/bin/env bash
# G2′ 灰度每日信義爬蟲（Ed 12-21 令「做 原先每天 03:00 的信義爬蟲」）。
# 內容＝出售清單頁（zip103）＋細節 8 張，全程經 egressd 受管出口，
# 桶 bsinyi＝頁次制唯一灰度桶。產出落 ~/Rebuild202612/gray-sinyi/（Ed 任務目錄慣例）。
# 失敗退出非零（cron 告警走 TG Home）；成功只留摘要行。
set -uo pipefail
GRAY=~/Rebuild202612/gray-sinyi
PY=~/Rebuild202612/hermes-egressd/.venv/bin/python   # playwright+websockets 全（12-21 實測 core venv 缺）
D=$(date +%F)
cd "$GRAY" || exit 1

# 讓路閘沿用舊鏈慣例（scanloop 未跑才繼續；目前循環 paused，閘必過）
if ! bash "$HOME/.hermes/scripts/scanloop_wait_idle.sh" 1200; then
  echo "$D 掃描循環仍在跑，今日信義灰度讓路跳過"; exit 0
fi

# 輪番前的桶像（斷料告警：熔斷開＝不硬打，直接報）
BRK=$($PY - <<'EOF'
import sys, json
sys.path.insert(0, '/home/kevin/Rebuild202612/hermes-egressd')
from egressd_sidecar.governor import UnixGovernor
g = UnixGovernor('/run/user/1000/hermes-egressd/egressd.sock')
s = g._rpc_sync('state', {'bucket': 'bsinyi'}, 15)
# egress #27 動態出口制：state 回 per-IP 桶字典（bsinyi@IP / bsinyi@local）
ks = [k for k in s if k.startswith('bsinyi')]
opens = [bool((s[k].get('breaker') or {}).get('open')) for k in ks]
used = sum(int((s[k].get('daily') or {}).get('used', 0)) for k in ks)
print(json.dumps({'n_egress': len(ks),
                  'all_breakers_open': bool(ks) and all(opens),
                  'daily_used': used}))
EOF
)
echo "pre: $BRK"
if echo "$BRK" | grep -q '"all_breakers_open": true'; then
  echo "$D bsinyi 熔斷中（protected），今日不硬打，待人工 breaker_reset"; exit 1
fi

GRAY_DETAIL=8 "$PY" gray_sinyi_round.py > "run_$D.log" 2>&1
RC=$?
[ -f billing.json ] && mv billing.json "billing_$D.json"
[ -f rows.jsonl ] && mv rows.jsonl "rows_$D.jsonl"
if [ $RC -ne 0 ]; then
  echo "$D 灰度爬蟲失敗 rc=$RC，見 run_$D.log"; tail -5 "run_$D.log"; exit $RC
fi

# 摘要一行＋歷史累計
~/Rebuild202612/hermes-egressd/.venv/bin/python - "$D" <<'EOF'
import json, sys, pathlib
d = sys.argv[1]
b = json.load(open(f"billing_{d}.json"))
ev = b["audit_bsinyi_events"]
rows = pathlib.Path(f"rows_{d}.jsonl").read_text(encoding="utf-8").splitlines()
line = {"date": d, "pages_open": ev.get("page_open", 0),
        "acquired": ev.get("acquire_ok", 0), "deny": ev.get("acquire_deny", 0),
        "hard_cap": ev.get("page_hard_cap", 0), "rows": len(rows),
        "errors": len(b["errors"]), "elapsed_s": b["elapsed_s"]}
with open("billing_history.jsonl", "a", encoding="utf-8") as f:
    f.write(json.dumps(line, ensure_ascii=False) + "\n")
print(f"{d} 信義灰度 OK｜頁次 {line['pages_open']}｜真請求 {line['acquired']}"
      f"｜deny {line['deny']}｜列 {line['rows']}｜{line['elapsed_s']}s")
if line["errors"]:
    print("WARN errors:", json.dumps(b["errors"][:3], ensure_ascii=False)[:400])
    sys.exit(1)   # 任一頁失敗＝非零收線，讓 cron 告警進 Home
EOF
