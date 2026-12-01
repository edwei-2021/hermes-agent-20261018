#!/bin/bash
# 5B 管線 detach 啟動器：不受 gateway 重啟影響（setsid 脫離 process group）
cd ~/Task5B || exit 1
# 11-12 修：scan 正常完成（scan.log 出現 ALL DONE）後就會退出，pgrep 查無進程≠中斷。
# 若只看 pgrep 會誤啟重複掃描；要重新掃描須先清 scan.log 的 ALL DONE 或手動直跑 t5b_scan.py。
pgrep -f t5b_scan.py >/dev/null 2>&1 || grep -q "ALL DONE" data/t5b/scan.log 2>/dev/null || setsid nohup python3 scripts/t5b/t5b_scan.py >> data/t5b/scan.log 2>&1 < /dev/null &
pgrep -f chain5b.sh >/dev/null 2>&1 || setsid nohup bash scripts/t5b/chain5b.sh >> data/t5b/chain5b.log 2>&1 < /dev/null &
sleep 6
echo "scan: $(pgrep -fc t5b_scan.py 2>/dev/null || echo 0) | chain: $(pgrep -fc chain5b.sh 2>/dev/null || echo 0)"
