#!/bin/bash
# v3 鏈：聯集池 cand→fetch(緩存自動跳)→elev→pick→audit2→layout→geoc→aucmatch→merge→dup→rules→band（全程寫 log）
cd ~/Task5
exec > >(tee ~/Task5/data/t5a/chain_v3.log) 2>&1
set -x
PY=python3
$PY scripts/t5a/t5a_cand_v3.py || exit 1
$PY scripts/t5a/t5a_fetch.py 0 1 || exit 1
$PY scripts/t5a/t5a_elev.py 2>&1 | tail -3
$PY scripts/t5a/t5a_pick.py 2>&1 | tail -6 || exit 1
$PY scripts/t5a/t5a_audit2.py 2>&1 | tail -2
$PY scripts/t5a/t5a_layout.py 2>&1 | tail -2
$PY scripts/t5a/t5a_geoc.py 2>&1 | tail -2
$PY scripts/t5a/t5a_aucmatch.py 2>&1 | tail -2
$PY scripts/t5a/t5a_merge.py 2>&1 | tail -4
$PY scripts/t5a/t5a_dup2.py 2>&1 | tail -1
$PY scripts/t5a/t5a_dup3.py 2>&1 | tail -1
$PY scripts/t5a/t5a_rules2.py 2>&1 | tail -3
$PY scripts/t5a/t5a_band.py 2>&1 | tail -1
echo CHAIN_V3_DONE
