-- Control for check 2: ASOS's real visit counts and calendar, but no true difference. How often does daily peeking "find" one?
with looks as (
    select treatment_id, look_no, is_final,
        users_control * users_treatment / (users_control + users_treatment) as info
    from {{ ref('fct_daily_reading') }}
    where metric_id = 1
),
steps as (
    select *, info - coalesce(lag(info) over (partition by treatment_id order by look_no), 0) as new_info from looks
),
paths as (
    select s.treatment_id, r.rep, s.is_final,
        sum(sqrt(greatest(s.new_info, 0)) * {{ normal_draw("s.treatment_id || '|' || s.look_no || '|' || r.rep") }})
            over (partition by s.treatment_id, r.rep order by s.look_no) / sqrt(s.info) as z
    from steps s, range({{ var('aa_peek_reps', 400) }}) r(rep)
)
select treatment_id, rep, max(abs(z)) as max_z, max(abs(z)) filter (where is_final) as final_z
from paths
group by all
