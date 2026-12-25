-- One row per Upworthy test: when it started and how many arms and viewers it had.
select
    test_id,
    min(created_at)::date as start_date,
    date_trunc('week', min(created_at))::date as start_week,
    count(*) as arms,
    sum(viewers) as viewers,
    sum(clicks) as clicks
from {{ ref('stg_upworthy_arm') }}
group by test_id
