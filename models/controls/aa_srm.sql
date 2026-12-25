-- Control for check 1: same tests, but viewers dealt out fairly by a random draw. Fails should be about 1 in 1,000.
-- The second scenario breaks one arm on purpose (it loses 10% of its viewers) to show the check does react.
with draws as (
    select t.test_id, r.rep, a.arm, t.viewers::double / t.arms as expected,
        {{ normal_draw("t.test_id || '|' || a.arm || '|' || r.rep") }} as g
    from {{ ref('dim_test') }} t, range(1, t.arms + 1) a(arm), range({{ var('aa_srm_reps', 10) }}) r(rep)
    where t.arms > 1
),
fair as (
    select test_id, rep, arm,
        greatest(round(expected + sqrt(expected) * (g - avg(g) over (partition by test_id, rep))), 1) as viewers
    from draws
),
scenarios as (
    select 'fair split' as scenario, * from fair
    union all
    select 'one arm loses 10%' as scenario, test_id, rep, arm, case when arm = 1 then round(viewers * 0.9) else viewers end from fair
),
statistic as (
    select scenario, test_id, rep, count(*) as arms, {{ srm_chi2('viewers') }} as chi2 from scenarios group by all
)
select scenario, count(*) as simulated_tests, avg((chi2 > crit_001)::int) as fail_rate, avg((chi2 > crit_01)::int) as fail_rate_at_01
from statistic s join {{ ref('chi2_critical') }} c on c.df = s.arms - 1
group by 1
