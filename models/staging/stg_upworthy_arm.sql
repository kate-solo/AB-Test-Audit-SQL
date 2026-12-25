-- One row per headline version (arm) shown in an Upworthy test, with viewers and clicks.
select
    clickability_test_id as test_id,
    row_number() over (partition by clickability_test_id order by created_at, impressions, clicks) as arm_no,
    created_at::timestamp as created_at,
    impressions::bigint as viewers,
    clicks::bigint as clicks,
    archive_file
from read_parquet('{{ var("data_dir") }}/upworthy.parquet')
