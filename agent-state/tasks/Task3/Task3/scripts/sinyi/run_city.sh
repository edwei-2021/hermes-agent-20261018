#!/bin/bash
# 信義房屋雙源掃描：報表管線前置步（Ed 11-19 規則：除 591 外必掃信義）
# 用法: run_city.sh 台南市 [高雄市 ...]；跑完後報告端(select3a/report3c)自動經 sinyi_load 取增量
# 防重入：lockdir；完成後寫 ~/.hermes/data/pool_registry.json 新鮮度
PV=/home/kevin/.hermes/installs/5871dde52aa74c7f/environments/c2e8246c8d4643b8b143536df9421bfa/venv/bin/python3
S=$(dirname "$0")/sinyi_scan.py
LOCK=/tmp/sinyi_scan.lock
if ! mkdir "$LOCK" 2>/dev/null; then echo "SINYI_RUN_SKIP locked (another run active)"; exit 0; fi
trap 'rmdir "$LOCK" 2>/dev/null' EXIT
for city in "$@"; do
  echo "== $city sale =="
  "$PV" "$S" "$city" --mode sale || echo "SINYI_SALE_FAIL $city"
  echo "== $city rent =="
  "$PV" "$S" "$city" --mode rent || echo "SINYI_RENT_FAIL $city"
done
"$PV" - "$@" <<'PYEOF'
import json, os, sys, datetime
reg_p = os.path.expanduser('~/.hermes/data/pool_registry.json')
reg = json.load(open(reg_p)) if os.path.exists(reg_p) else {}
now = datetime.datetime.now().isoformat(timespec='seconds')
for city in sys.argv[1:]:
    for mode in ('sale', 'rent'):
        f = os.path.expanduser(f'~/Task3/data/sinyi/{city}_{mode}.jsonl')
        if os.path.exists(f):
            n = sum(1 for _ in open(f))
            reg[f'sinyi_{city}_{mode}'] = {'path': f, 'rows': n, 'last_updated': now,
                                           'source': 'sinyi.com.tw', 'note': '信義房屋掛牌池(雙源)'}
json.dump(reg, open(reg_p, 'w'), ensure_ascii=False, indent=1)
print('registry updated')
PYEOF
echo SINYI_RUN_DONE "$*"
