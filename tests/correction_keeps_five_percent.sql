-- With identical versions, the corrected rule must be wrong at most about 5% of the time.
select * from {{ ref('aa_multiple') }} where corrected_rate > 0.06
