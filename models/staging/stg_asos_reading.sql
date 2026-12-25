-- One row per ASOS experiment, treatment, metric and reading; readings are cumulative since the start.
select
    experiment_id || '-' || variant_id as treatment_id,
    experiment_id,
    variant_id,
    metric_id,
    round(time_since_start * 2) / 2 as days_since_start,
    count_c as users_control,
    count_t as users_treatment,
    mean_c as mean_control,
    mean_t as mean_treatment,
    variance_c as variance_control,
    variance_t as variance_treatment
from read_parquet('{{ var("data_dir") }}/asos.parquet')
