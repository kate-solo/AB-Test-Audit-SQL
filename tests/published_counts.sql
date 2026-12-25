-- Our counts must equal the counts published by the data owners (Upworthy archive page, ASOS datasheet).
{{ config(tags=['full_data']) }}
with ours as (
    select 'upworthy ' || archive_file as source, count(*) as n_rows, count(distinct test_id) as units
    from {{ ref('stg_upworthy_arm') }} group by archive_file
    union all
    select 'upworthy total', count(*), count(distinct test_id) from {{ ref('stg_upworthy_arm') }}
    union all
    select 'asos', count(*), count(distinct experiment_id) from {{ ref('stg_asos_reading') }}
),
published(source, n_rows, units) as (
    values ('upworthy exploratory', 22666, 4873), ('upworthy confirmatory', 105551, 22743),
           ('upworthy total', null, 32487), ('asos', 24153, 78)
)
select * from published p left join ours o using (source)
where o.source is null or o.units <> p.units or o.n_rows <> coalesce(p.n_rows, o.n_rows)
