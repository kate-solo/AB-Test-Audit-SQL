-- Check 2: which "winners" seen on some day were gone by the last day?
select
    comparison_id,
    metric_id,
    count(*) as looks,
    bool_or(abs(z) > 1.96) as significant_on_some_day,
    bool_or(abs(z) > 1.96 and is_final) as significant_at_end,
    min(day_no) filter (where abs(z) > 1.96) as first_significant_day,
    max(day_no) as last_day
from {{ ref('fct_daily_reading') }}
group by all
