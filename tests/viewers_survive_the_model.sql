-- No viewer or click may be lost or doubled between the arm table and the test table.
select * from (select sum(viewers) as v, sum(clicks) as c from {{ ref('fct_arm') }}) f,
              (select sum(viewers) as v, sum(clicks) as c from {{ ref('dim_test') }}) d
where f.v <> d.v or f.c <> d.c
