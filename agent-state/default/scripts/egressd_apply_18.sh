#!/usr/bin/env bash
# 啟用 egressd #18（中文域名入冊）：閒置時重啟 daemon＋驗證回執。
# drain 閘＝全桶 pages_open=0 且 outstanding=0 才重啟；不满足就静默讓路。
set -euo pipefail
REPO="$HOME/Rebuild202612/hermes-egressd"
PROBE="$HOME/.hermes/scripts/egressd_state_probe.py"
MARK="$HOME/.hermes/data/egressd/apply18.done"
[ -f "$MARK" ] && exit 0   # 已生效過＝静默

SUM=$("$REPO/.venv/bin/python" "$PROBE" state) || { echo "egressd #18 生效失敗：state 探測不可達"; exit 1; }
echo "$SUM" | grep -q 'total pages_open: 0 | total outstanding: 0' || {
  echo "egressd #18 生效跳過：尚有 in-flight（${SUM}），留待下一窗口"; exit 0; }

systemctl --user restart hermes-egressd
sleep 3
SUM2=$("$REPO/.venv/bin/python" "$PROBE" state) || { echo "egressd #18 生效失敗：重啟後 state 不可達"; exit 1; }
SHA=$(cd "$REPO" && "$REPO/.venv/bin/python" -c "from egressd.policy import load; print(load('$REPO/policy/buckets.yaml')[1][:8])")
echo "egressd #18 已生效｜重啟後 $SUM2｜政策 sha ${SHA}（預期 f3ab57e5）"
echo "$SUM2" | grep -q 'total pages_open: 0 | total outstanding: 0' || echo "警告：重啟後 state 異常"
[ "$SHA" = "f3ab57e5" ] || echo "警告：政策 sha 與預期 f3ab57e5 不符"

mkdir -p "$(dirname "$MARK")"; touch "$MARK"   # 收尾補記：生效完成標記（缺這行會每晚重啟一次）
