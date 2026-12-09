#!/bin/bash
# 12-09 車位誤染修正：全庫 reparse（新 s591 車位結構信號生效）
cd ~/HouseDB/proto/skills/real-estate/listing-db-pipeline/scripts
export PYTHONPATH=.
python3 -m housedb --db /mnt/d/h-data/housedb/houses.db --data-dir /mnt/d/h-data/housedb reparse
echo "REPARSE_EXIT=$?"
