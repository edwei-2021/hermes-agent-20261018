#!/bin/bash
# 等目前信義掃描（lockdir 持有）結束後，接掃台北市（5A 雙源需要）
while [ -d /tmp/sinyi_scan.lock ]; do sleep 120; done
bash ~/Task3/scripts/sinyi/run_city.sh 台北市 >> ~/Task3/data/sinyi/run_1119.log 2>&1
