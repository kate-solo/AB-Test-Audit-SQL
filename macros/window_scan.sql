{# CTEs that score every possible start/end day; `relation` needs start_date and failed. Ends with the CTE `scored`. #}
{% macro window_scan(relation) %}
daily as (
    select start_date as day, count(*) as tests, sum(failed::int) as fails
    from {{ relation }}
    group by 1
),
running as (
    select
        day,
        sum(tests) over w as cum_tests,
        sum(fails) over w as cum_fails,
        sum(tests) over w - tests as before_tests,
        sum(fails) over w - fails as before_fails
    from daily
    window w as (order by day)
),
total as (select sum(tests)::double as n, sum(fails)::double as f from daily),
windows as (
    select
        a.day as first_day,
        b.day as last_day,
        (b.cum_tests - a.before_tests)::double as n_in,
        (b.cum_fails - a.before_fails)::double as f_in,
        t.n - (b.cum_tests - a.before_tests) as n_out,
        t.f - (b.cum_fails - a.before_fails) as f_out,
        t.n, t.f
    from running a
    join running b on b.day >= a.day
    cross join total t
),
scored as (
    select *,
        {{ bernoulli_ll('f_in', 'n_in') }} + {{ bernoulli_ll('f_out', 'n_out') }} - {{ bernoulli_ll('f', 'n') }} as score
    from windows
    where n_in >= 100 and n_out >= 100 and f_in / n_in > f_out / n_out
)
{% endmacro %}
