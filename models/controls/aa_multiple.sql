-- Control for check 3: same tests, but every version gets the same true click rate. How often does some pair still "win"?
with fair as (
    select a.test_id, a.arm_no, a.viewers,
        greatest(round(a.viewers * p.rate + sqrt(a.viewers * p.rate * (1 - p.rate))
            * {{ normal_draw("'mc|' || a.arm_id") }}), 0) as clicks
    from {{ ref('fct_arm') }} a
    join (select test_id, clicks::double / viewers as rate from {{ ref('dim_test') }}) p using (test_id)
    join {{ ref('multiple_comparisons') }} m using (test_id)
),
per_test as (
    select a.test_id, count(*) as comparisons,
        coalesce(max(abs({{ two_rate_z('a.clicks', 'a.viewers', 'b.clicks', 'b.viewers') }})), 0) as max_z
    from fair a join fair b on a.test_id = b.test_id and a.arm_no < b.arm_no
    group by a.test_id
)
select count(*) as fair_tests, avg((max_z > 1.96)::int) as naive_rate, avg((max_z > z_two_sided_05)::int) as corrected_rate
from per_test join {{ ref('z_critical') }} using (comparisons)
