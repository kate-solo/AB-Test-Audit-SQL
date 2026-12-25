-- Check 1: did each version get its fair share of viewers? A fail means a gap that chance produces once in 1,000 tests.
with statistic as (
    select test_id, count(*) as arms, {{ srm_chi2('viewers') }} as chi2, max(viewers)::double / min(viewers) as max_min_ratio
    from {{ ref('fct_arm') }}
    group by test_id
    having count(*) > 1
)
select
    s.test_id, t.start_date, t.start_week, s.arms, t.viewers, s.chi2, s.max_min_ratio,
    s.chi2 > c.crit_001 as failed,
    s.chi2 > c.crit_01 as failed_at_01
from statistic s
join {{ ref('dim_test') }} t using (test_id)
join {{ ref('chi2_critical') }} c on c.df = s.arms - 1
