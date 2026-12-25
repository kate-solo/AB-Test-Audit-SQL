#!/bin/bash
# Downloads the two open datasets (both CC BY 4.0) from OSF and checks the published md5 of each file.
set -euo pipefail
cd "$(dirname "$0")/.."; mkdir -p data/raw
[ -f data/raw/upworthy.parquet ] && [ -f data/raw/asos.parquet ] && { echo "data already there"; exit 0; }
get() { # osf-id  md5  local-name
  [ -f "data/raw/$3" ] || curl -fsSL "https://osf.io/download/$1/" -o "data/raw/$3"
  sum=$( (md5 -q "data/raw/$3" 2>/dev/null || md5sum "data/raw/$3") | cut -d' ' -f1)
  [ "$sum" = "$2" ] || { echo "md5 mismatch: $3 ($sum)"; exit 1; }
  echo "ok  $3"
}
# Upworthy Research Archive, osf.io/jd64p
get 3vqmp ee2bcfd3855fd721cfcedbef006bf21f upworthy_exploratory.csv
get vy8mj a1ea1021404a0cf05e9ced817240db76 upworthy_confirmatory.csv
get ynf3k 7943dea718200d71b4ea1b50e01ca690 upworthy_holdout.csv
# ASOS Digital Experiments Dataset, osf.io/64jsb
get 62t7f 03091f1126f676302d31bb5c53abcc3c asos.parquet
python scripts/slim.py
