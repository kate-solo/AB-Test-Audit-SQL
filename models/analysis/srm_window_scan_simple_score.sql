-- Is the window sensitive to how it is scored? Same search, scored with a plain z value for the gap between two fail rates.
with {{ window_scan(ref('srm_by_test')) }}
select first_day, last_day, n_in as tests_inside,
    (f_in / n_in - f_out / n_out) / sqrt((f / n) * (1 - f / n) * (1 / n_in + 1 / n_out)) as z
from scored
order by z desc
limit 1
