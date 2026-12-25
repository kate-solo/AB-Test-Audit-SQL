-- Weekly share of tests that fail the fair-split check (feeds the chart).
select start_week, count(*) as tests, sum(failed::int) as failed, avg(failed::int) as fail_rate
from {{ ref('srm_by_test') }}
group by 1
