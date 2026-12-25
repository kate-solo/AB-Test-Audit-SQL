-- With no true difference, looking once at the end must be wrong about 5% of the time.
select rate from (select avg((final_z > 1.96)::int) as rate from {{ ref('aa_peeking') }}) where rate not between 0.04 and 0.06
