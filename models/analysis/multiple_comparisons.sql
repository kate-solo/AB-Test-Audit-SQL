-- Check 3: with many versions per test, how many "significant" winners survive once every pair compared is counted?
-- Tests in the announced window are left out because their viewers were not assigned at random.
with healthy as (
    select t.test_id
    from {{ ref('srm_by_test') }} t cross join {{ ref('announced_window') }} w
    where t.start_date not between w.first_day and w.last_day and not t.failed
),
pairs as (
    select
        a.test_id,
        abs({{ two_rate_z('a.clicks', 'a.viewers', 'b.clicks', 'b.viewers') }}) as z
    from {{ ref('fct_arm') }} a
    join {{ ref('fct_arm') }} b on a.test_id = b.test_id and a.arm_no < b.arm_no
    join healthy h on h.test_id = a.test_id
),
per_test as (select test_id, count(*) as comparisons, coalesce(max(z), 0) as max_z from pairs group by test_id)
select p.test_id, p.comparisons, p.max_z, p.max_z > 1.96 as naive_winner, p.max_z > c.z_two_sided_05 as corrected_winner
from per_test p
join {{ ref('z_critical') }} c using (comparisons)
