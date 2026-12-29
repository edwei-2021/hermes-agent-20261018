#!/bin/bash
# 跨出口同時性警報投遞（B 案，Ed 12-28）：扫 egressd 審計尾的新警報→TG Home DM。
# 投遞鏈同 strata 範本：tgwrap 預設目標已釘 Home DM（禁進群）。
d="$(cd "$(dirname "$0")" && pwd)"
bash "$d/tgwrap.sh" cross_egress_watch.py
