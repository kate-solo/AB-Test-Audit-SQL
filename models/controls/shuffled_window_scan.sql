-- Control for the window search: shuffle pass/fail across dates. A search that "finds" a window here would be useless.
with outcomes as (select failed, row_number() over (order by md5(test_id)) as k from {{ ref('srm_by_test') }}),
dates as (select start_date, row_number() over (order by md5('date|' || test_id)) as k from {{ ref('srm_by_test') }}),
shuffled as (select d.start_date, o.failed from dates d join outcomes o using (k)),
{{ window_scan('shuffled') }}
select first_day, last_day, n_in as tests_inside, f_in / n_in as fail_rate_inside, f_out / n_out as fail_rate_outside, score
from scored
order by score desc
limit 1
