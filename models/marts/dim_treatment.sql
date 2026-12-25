-- One row per ASOS treatment: how long it ran.
select treatment_id, experiment_id, variant_id, max(days_since_start) as days_run
from {{ ref('stg_asos_reading') }}
group by all
