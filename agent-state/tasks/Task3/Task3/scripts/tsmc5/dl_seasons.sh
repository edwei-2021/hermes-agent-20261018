#!/bin/bash
# 抓 12 季 lvr CSV zip（112S4~115S3）→ 解 k 租賃相關 csv 到 season_ext
set -u
S=/mnt/d/h-data/lvr-cache/season
E=$S/ext
mkdir -p "$E"
for q in 112S4 113S1 113S2 113S3 113S4 114S1 114S2 114S3 114S4 115S1 115S2 115S3; do
  if [ ! -s "$S/$q.zip" ]; then
    curl -sL --max-time 300 -A "Mozilla/5.0" "https://plvr.land.moi.gov.tw/DownloadSeason?season=$q&type=zip&fileName=lvr_landcsv.zip" -o "$S/$q.zip" || echo "$q DL FAIL"
  fi
  sz=$(stat -c%s "$S/$q.zip" 2>/dev/null || echo 0)
  if [ "$sz" -lt 1000000 ]; then echo "$q BAD SIZE $sz"; continue; fi
  if [ ! -d "$E/$q" ]; then
    mkdir -p "$E/$q"
    unzip -oq "$S/$q.zip" -d "$S/z$q" || { echo "$q UNZIP FAIL"; continue; }
    # zip 內可能再包一層
    find "$S/z$q" -name "*_lvr_land_c.csv" -o -name "*_lvr_land_c_build.csv" | while read f; do
      cp "$f" "$E/$q/$(basename $f)" 2>/dev/null
    done
    if [ -f "$S/z$q/Download.csv" ]; then cp "$S/z$q/Download.csv" "$E/$q/Download.csv"; fi
    rm -rf "$S/z$q"
  fi
  echo "$q done $(ls "$E/$q" | wc -l) files"
done
echo ALL_DONE
