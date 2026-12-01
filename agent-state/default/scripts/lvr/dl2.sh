#!/bin/bash
cd ~/.hermes/cache/lvr/zip
rm -f test.zip
for s in 112S4 113S1 113S2 113S3 113S4 114S1 114S2 114S3 114S4 115S1 115S2 115S3; do
  curl -s --retry 3 "https://plvr.land.moi.gov.tw/DownloadSeason?season=$s&type=zip&fileName=lvr_landcsv.zip" -o $s.zip
  echo "$s: $(stat -c%s $s.zip) bytes"
  mkdir -p ../csv/$s
  unzip -oq $s.zip -d ../csv/$s || echo "unzip fail $s"
done
echo ALL_DONE
find ../csv -name "*.csv" | head -20
