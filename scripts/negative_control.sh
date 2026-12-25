#!/bin/bash
# Breaks the data on purpose (3,000 arms are counted twice) and expects the dbt tests to fail.
set -uo pipefail
cd "$(dirname "$0")/.."; mkdir -p data/raw/broken
cp data/raw/asos.parquet data/raw/broken/
python - <<'PY'
import duckdb
duckdb.sql("""copy (select * from 'data/raw/upworthy.parquet'
    union all select * from (select * from 'data/raw/upworthy.parquet' using sample reservoir(3000 rows) repeatable (7)))
    to 'data/raw/broken/upworthy.parquet' (format parquet)""")
PY
AUDIT_DB=broken.duckdb dbt build --profiles-dir . --vars '{data_dir: data/raw/broken}' > logs/negative_control.log 2>&1
code=$?
grep -E "Failed|Summary" logs/negative_control.log
rm -rf data/raw/broken broken.duckdb
[ $code -ne 0 ] && echo "GOOD: broken data was caught" || { echo "BAD: broken data passed"; exit 1; }
