-- One row per arm; viewers and clicks are the facts, the test is the dimension.
select test_id || '-' || arm_no as arm_id, test_id, arm_no, viewers, clicks
from {{ ref('stg_upworthy_arm') }}
