#!/bin/bash
# 任務5A v2 基線鏈：cand(v2池)→fetch→elev→pick→audit2→layout→geoc→aucmatch→merge
set -x
cd ~/Task5
PY=python3
# 1) cand 改讀 v2 池
sed 's#台北市.jsonl#台北市_v2.jsonl#; s#audit_cand.json#audit_cand_v2.json#; s#cand.json#cand.json#' scripts/t5a/t5a_cand.py > scripts/t5a/t5a_cand_v2.py
$PY scripts/t5a/t5a_cand_v2.py || exit 1
# 2) 詳情增量（新件自動補抓）
$PY scripts/t5a/t5a_fetch.py 0 1 || exit 1
# 3) 電梯/HTML 覆核 + 選件
$PY scripts/t5a/t5a_elev.py 2>&1 | tail -3
$PY scripts/t5a/t5a_pick.py 2>&1 | tail -6 || exit 1
# 4) 全量稽核（新+舊）
$PY scripts/t5a/t5a_audit2.py 2>&1 | tail -2
$PY scripts/t5a/t5a_layout.py 2>&1 | tail -2
$PY scripts/t5a/t5a_geoc.py 2>&1 | tail -2
$PY scripts/t5a/t5a_aucmatch.py 2>&1 | tail -2
# 5) 三軌合併＋去重＋小公寓規則＋分帶
$PY scripts/t5a/t5a_merge.py 2>&1 | tail -4
$PY scripts/t5a/t5a_dup2.py 2>&1 | tail -1
$PY scripts/t5a/t5a_dup3.py 2>&1 | tail -1
$PY scripts/t5a/t5a_rules2.py 2>&1 | tail -3
$PY scripts/t5a/t5a_band.py 2>&1 | tail -1
echo CHAIN_V2_DONE
