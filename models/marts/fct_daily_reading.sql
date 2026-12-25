-- What an analyst sees when opening the test once a day: the last reading of each day and its z score.
with last_of_day as (
    select *, ceil(days_since_start)::int as day_no
    from {{ ref('stg_asos_reading') }}
    where variance_control > 0 and variance_treatment > 0
    qualify row_number() over (
        partition by treatment_id, metric_id, ceil(days_since_start)
        order by days_since_start desc
    ) = 1
)
select
    treatment_id || '-' || metric_id as comparison_id,
    treatment_id,
    metric_id,
    day_no,
    users_control,
    users_treatment,
    (mean_treatment - mean_control)
        / sqrt(variance_treatment / users_treatment + variance_control / users_control) as z,
    row_number() over (partition by treatment_id, metric_id order by day_no) as look_no,
    row_number() over (partition by treatment_id, metric_id order by day_no desc) = 1 as is_final
from last_of_day
