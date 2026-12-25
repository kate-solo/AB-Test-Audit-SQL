-- False alarm rate on fairly split tests must sit at the level we asked for (1 in 1,000).
select * from {{ ref('aa_srm') }} where scenario = 'fair split' and fail_rate not between 0.0005 and 0.0015
