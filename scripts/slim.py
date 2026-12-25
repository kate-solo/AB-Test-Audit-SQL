"""Keeps only the numeric columns the audit needs (no headlines or text) and drops the large CSV files."""
import glob, os, duckdb

if glob.glob("data/raw/upworthy_*.csv"):
    duckdb.sql("""
        copy (
            select clickability_test_id, created_at, impressions, clicks,
                   regexp_extract(filename, 'upworthy_(\\w+)', 1) as archive_file
            from read_csv('data/raw/upworthy_*.csv', union_by_name = true, filename = true)
        ) to 'data/raw/upworthy.parquet' (format parquet, compression zstd)""")
    for f in glob.glob("data/raw/upworthy_*.csv"):
        os.remove(f)
print(duckdb.sql("select count(*) as arms, count(distinct clickability_test_id) as tests from 'data/raw/upworthy.parquet'"))
