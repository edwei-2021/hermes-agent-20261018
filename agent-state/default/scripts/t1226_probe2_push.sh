#!/usr/bin/env bash
# 12-26 一次性：對手機下台南區探測 probe2（rid=13，約 39 頁≒14 分；隔日額度已歸零）
/home/kevin/Task1222A/scripts/drop_cmd.sh mode=probe city=tn regionid=13 sectionprobe=1
echo "已下達台南區探測（rid=13 驗證＋區盤點，約 39 頁≒14 分）；結果自動傳回，03:10 H 判讀後自動轉掃描（東區→北區→全市）"
