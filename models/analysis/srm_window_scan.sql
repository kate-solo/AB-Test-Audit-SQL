-- Without being told when it broke: which start and end day best split the archive into "broken" and "healthy"?
-- Every possible window is scored with a likelihood ratio; the best one wins (a scan statistic).
with {{ window_scan(ref('srm_by_test')) }}
select first_day, last_day, n_in as tests_inside, f_in / n_in as fail_rate_inside, f_out / n_out as fail_rate_outside, score
from scored
order by score desc
limit 20
