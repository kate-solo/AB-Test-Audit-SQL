"""Small extract for the automated tests: about 1 in 10 Upworthy tests and 15 ASOS experiments, all columns numeric."""
import duckdb

duckdb.sql("""copy (from 'data/raw/upworthy.parquet' where md5_number_lower(clickability_test_id) % 10 = 0 order by clickability_test_id, created_at)
              to 'data/sample/upworthy.parquet' (format parquet, compression zstd)""")
duckdb.sql("""copy (from 'data/raw/asos.parquet' where experiment_id in
                (select distinct experiment_id from 'data/raw/asos.parquet' order by md5(experiment_id) limit 15))
              to 'data/sample/asos.parquet' (format parquet, compression zstd)""")
