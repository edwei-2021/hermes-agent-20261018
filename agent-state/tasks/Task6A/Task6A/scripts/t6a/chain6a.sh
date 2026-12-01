#!/bin/bash
# 任務6A 前置鏈：門牌匯入 → 在售掃描 → 租屋掃描（各自可斷點續跑）
D=~/Task6A/data/t6a
S=~/Task6A/scripts/t6a
mkdir -p $D
echo "[chain6a] start $(date '+%F %T')" >> $D/chain6a.log
python3 $S/door_import.py >> $D/import.log 2>&1 && echo "IMPORT_OK $(date '+%T')" >> $D/chain6a.log || echo "IMPORT_FAIL $(date '+%T')" >> $D/chain6a.log
python3 $S/sale_scan.py >> $D/sale.log 2>&1 && echo "SALE_OK $(date '+%T')" >> $D/chain6a.log || echo "SALE_FAIL $(date '+%T')" >> $D/chain6a.log
python3 $S/rent_scan.py >> $D/rent.log 2>&1 && echo "RENT_OK $(date '+%T')" >> $D/chain6a.log || echo "RENT_FAIL $(date '+%T')" >> $D/chain6a.log
echo "CHAIN6A_DONE $(date '+%F %T')" >> $D/chain6a.log
