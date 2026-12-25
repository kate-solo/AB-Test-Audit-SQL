-- The window found without the answer should start and end within a week of the announced one.
{{ config(tags=['full_data']) }}
select s.*
from (select * from {{ ref('srm_window_scan') }} order by score desc limit 1) s cross join {{ ref('announced_window') }} w
where abs(date_diff('day', s.first_day, w.first_day)) > 7 or abs(date_diff('day', s.last_day, w.last_day)) > 7
