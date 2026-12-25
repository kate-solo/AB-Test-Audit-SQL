-- Only now open the answer: how do fail rates compare with the period the data owners announced as unreliable?
select
    case
        when t.start_date < w.first_day then '1 before'
        when t.start_date <= w.last_day then '2 announced window'
        else '3 after'
    end as period,
    count(*) as tests,
    sum(t.failed::int) as failed,
    avg(t.failed::int) as fail_rate,
    avg(t.failed_at_01::int) as fail_rate_at_01,
    median(t.max_min_ratio) as median_max_min_ratio
from {{ ref('srm_by_test') }} t
cross join {{ ref('announced_window') }} w
group by 1
